# -*- coding: utf-8 -*-
"""
Extractor de tablas usando pdfplumber
Con manejo especial para valores concatenados con saltos de linea
"""

import sys
import io
import json

# Forzar UTF-8 en la salida
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import pdfplumber
import pandas as pd
import re
from typing import List, Dict


def split_concatenated_values(value):
    """Divide valores concatenados con saltos de linea."""
    if pd.isna(value):
        return []
    value = str(value)
    parts = re.split(r'[\n\r]+', value)
    parts = [p.strip() for p in parts if p.strip()]
    return parts


def expand_rows(df):
    """Expande filas que tienen valores concatenados."""
    if df.empty:
        return df
    
    rows_to_add = []
    
    for idx, row in df.iterrows():
        split_results = [split_concatenated_values(val) for val in row.values]
        max_parts = max(len(parts) for parts in split_results) if split_results else 1
        
        if max_parts > 1:
            for i in range(max_parts):
                new_row = {}
                for col_idx, col_name in enumerate(df.columns):
                    parts = split_results[col_idx]
                    new_row[col_name] = parts[i] if i < len(parts) else ""
                rows_to_add.append(new_row)
        else:
            rows_to_add.append(row.to_dict())
    
    return pd.DataFrame(rows_to_add) if rows_to_add else df


class TableExtractor:
    """Extractor de tablas usando pdfplumber."""
    
    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
    
    def extract_all(self) -> List[pd.DataFrame]:
        """Extrae todas las tablas del PDF."""
        all_tables = []
        
        with pdfplumber.open(self.pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages, 1):
                print(f"Procesando pagina {page_num}...", file=sys.stderr)
                
                # Extraer con líneas verticales
                tables = page.extract_tables(table_settings={
                    "vertical_strategy": "lines",
                    "horizontal_strategy": "lines",
                    "intersection_tolerance": 3,
                    "intersection_x_tolerance": 3,
                })
                
                if tables:
                    all_tables.extend(tables)
                    print(f"  [+] {len(tables)} tablas", file=sys.stderr)
        
        return all_tables
    
    def get_records(self) -> List[Dict]:
        """Extrae todos los registros como lista de diccionarios."""
        all_records = []
        
        tables = self.extract_all()
        
        for table in tables:
            if not table or len(table) < 2:
                continue
            
            headers = table[0]
            data = table[1:]
            df = pd.DataFrame(data, columns=headers)
            
            # Limpiar DataFrame
            df = df.dropna(how='all')
            df = df.apply(lambda x: x.map(lambda v: str(v).strip() if pd.notna(v) else v) if x.dtype == "object" else x)
            df = df[(df != '').any(axis=1)]
            
            # Expandir filas
            df = expand_rows(df)
            
            # Convertir a diccionarios
            for _, row in df.iterrows():
                record = {}
                for col in df.columns:
                    record[col] = str(row[col]) if pd.notna(row[col]) else ""
                all_records.append(record)
        
        print(f"Total registros: {len(all_records)}", file=sys.stderr)
        return all_records


def main():
    if len(sys.argv) < 2:
        print("Uso: python table_extractor.py <archivo_pdf>", file=sys.stderr)
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    
    extractor = TableExtractor(pdf_path)
    records = extractor.get_records()
    
    # Output JSON
    print(json.dumps(records, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
