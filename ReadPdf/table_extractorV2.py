# -*- coding: utf-8 -*-
"""
Extractor de tablas de PDF - Versión mejorada
Maneja campos fragmentados correctamente
"""
import sys
import io
import json
import pdfplumber
import pandas as pd
import re
from typing import List, Dict


# Configuración de salida UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')


def clean_text(text: str) -> str:
    """Limpia texto."""
    if not text:
        return ""
    cleaned = re.sub(r'[\n\r]+', ' ', str(text))
    cleaned = ' '.join(cleaned.split())
    return cleaned


def concatenate_all_parts(parts: List[str]) -> str:
    """Concatena todas las partes desde cero hasta la última palabra."""
    if not parts:
        return ""
    
    # Unir todas las partes con espacio
    result = ' '.join(parts)
    
    # Si solo hay una parte, verificar si la última palabra está incompleta
    if len(parts) == 1:
        return result
    
    # Detectar si la última palabra está incompleta (cortada por salto de línea)
    # Una palabra incompleta generalmente: - No tiene sufijo común (SA, DE, CV, etc.)
    # - Es más corta que las otras palabras
    last_word = parts[-1] if parts else ""
    
    # Verificar si la última palabra parece incompleta
    # Si la última palabra es muy corta comparada con las otras, podría estar incompleta
    if last_word and len(last_word) < 4:
        # Mover la primera palabra al final
        first_word = parts[0]
        middle = parts[1:]
        result = ' '.join(middle + [first_word])
    
    return result


def split_cell_value(value) -> List[str]:
    """Divide el valor de una celda por saltos de línea."""
    if pd.isna(value) or value is None:
        return [""]
    
    text = str(value)
    if '\n' in text:
        parts = text.split('\n')
        parts = [p.strip() for p in parts if p.strip()]
        return parts if parts else [""]
    else:
        return [clean_text(text)]


def extract_records_from_table(table: List[List]) -> List[Dict[str, str]]:
    """Extrae registros individuales de una tabla."""
    if not table or len(table) < 2:
        return []
    
    headers = table[0]
    all_data = table[1:]
    
    # Normalizar headers
    normalized_headers = []
    for h in headers:
        if h:
            h_clean = clean_text(h)
            h_clean = h_clean.replace('\n', ' ').strip()
            normalized_headers.append(h_clean)
        else:
            normalized_headers.append(f"COL_{len(normalized_headers)}")
    
    # Campos que pueden estar fragmentados
    fragmented_fields = ["Usuario Final", "Sub ID vendor"]
    
    all_records = []
    
    for row in all_data:
        if not row or len(row) < 2:
            continue
        
        # Contar registros solo de la primera columna (No.)
        first_cell = str(row[0]) if row[0] else ""
        numbers = re.findall(r'\d+', first_cell)
        record_count = len(numbers)
        
        if record_count == 0:
            continue
        
        # Preparar partes para cada columna
        column_parts = {}
        for col_idx, header in enumerate(normalized_headers):
            if col_idx < len(row):
                column_parts[header] = split_cell_value(row[col_idx])
            else:
                column_parts[header] = [""]
        
        # Para "Usuario Final", distribuir las partes entre los registros
        if "Usuario Final" in column_parts and record_count > 0:
            usuario_parts = column_parts["Usuario Final"]
            parts_per_record = len(usuario_parts) // record_count
            
            if parts_per_record > 1:
                # Redistribuir: cada registro toma parts_per_record partes consecutivas
                new_usuario_parts = []
                for i in range(record_count):
                    start_idx = i * parts_per_record
                    end_idx = start_idx + parts_per_record
                    group = usuario_parts[start_idx:end_idx]
                    # Concatenar partes
                    concatenated = ' '.join(group)
                    new_usuario_parts.append(concatenated)
                column_parts["Usuario Final"] = new_usuario_parts
            else:
                # Solo hay una parte por registro
                column_parts["Usuario Final"] = usuario_parts[:record_count]
        
        # Para "Sub ID vendor", distribuir las partes entre los registros
        if "Sub ID vendor" in column_parts and record_count > 0:
            subid_parts = column_parts["Sub ID vendor"]
            parts_per_record = len(subid_parts) // record_count
            
            # Si hay más partes que registros, distribuir
            if parts_per_record >= 1:
                # Tomar solo las primeras record_count partes (una por registro)
                new_uuid_parts=[]
                for i in range(record_count):
                    start_idx = i * parts_per_record
                    end_idx = start_idx + parts_per_record
                    group = subid_parts[start_idx:end_idx]
                
                    concatenated = ' '.join(group)
                    new_uuid_parts.append(concatenated)
                column_parts["Sub ID vendor"] = new_uuid_parts
            else:
                column_parts["Sub ID vendor"] = subid_parts[:record_count]
              
        
        # Para "SKU", tomar solo las primeras partes por registro
        if "SKU" in column_parts and record_count > 0:
            sku_parts = column_parts["SKU"]
            parts_per_record = len(sku_parts) // record_count
            
            if parts_per_record >= 1:
                new_sku_parts = []
                for i in range(record_count):
                    start_idx = i * parts_per_record
                    end_idx = start_idx + parts_per_record
                    group = sku_parts[start_idx:end_idx]
                    concatenated = ' '.join(group)
                    new_sku_parts.append(concatenated)
                column_parts["SKU"] = new_sku_parts
            else:
                column_parts["SKU"] = sku_parts[:record_count]
        
        # Para "#Pedido / #OC", tomar solo las primeras partes por registro
        if "#Pedido / #OC" in column_parts and record_count > 0:
            pedido_parts = column_parts["#Pedido / #OC"]
            parts_per_record = len(pedido_parts) // record_count
            
            if parts_per_record >= 1:
                new_pedido_parts = []
                for i in range(record_count):
                    start_idx = i * parts_per_record
                    end_idx = start_idx + parts_per_record
                    group = pedido_parts[start_idx:end_idx]
                    concatenated = ' '.join(group)
                    new_pedido_parts.append(concatenated)
                column_parts["#Pedido / #OC"] = new_pedido_parts

            else:
                column_parts["#Pedido / #OC"] = pedido_parts[:record_count]
        
        for field in fragmented_fields:
            if field in column_parts:
                parts = column_parts[field]
                if len(parts) > record_count:
                    # Tomar las primeras record_count partes
                    # (asumimos que las primeras partes corresponden a los primeros registros)
                    column_parts[field] = parts[:record_count]
        
        # Crear un registro por cada parte
        for i in range(record_count):
            record = {}
            for header, parts in column_parts.items():
                if i < len(parts):
                    record[header] = parts[i]
                else:
                    # Si no hay suficientes partes, concatenar lo que hay
                    if header == "Usuario Final":
                        record[header] = concatenate_all_parts(parts)
                    else:
                        record[header] = ""
            
            if record.get("No.") or record.get("SKU") or record.get("DESCRIPCION"):
                all_records.append(record)
    
    return all_records


def extract_all_records(pdf_path: str) -> List[Dict[str, str]]:
    """Extrae todos los registros del PDF."""
    all_records = []
    
    with pdfplumber.open(pdf_path) as pdf:
        for page_num, page in enumerate(pdf.pages, 1):
            print(f"Procesando pagina {page_num}...", file=sys.stderr)
            
            tables = page.extract_tables()
            
            page_records = 0
            for table in tables:
                records = extract_records_from_table(table)
                all_records.extend(records)
                page_records += len(records)
            
            print(f"  [+] {page_records} registros", file=sys.stderr)
    
    return all_records


def main():

    pdf_path = sys.argv[1]
    records = extract_all_records(pdf_path)
    
        # Output JSON
    print(json.dumps(records, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
