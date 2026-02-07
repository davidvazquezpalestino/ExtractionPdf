namespace ReadPdf;

internal class Program
{
    static void Main(string[] args)
    {


        foreach (FileInfo fileInfo in new DirectoryInfo("C:\\Users\\vazqu\\Downloads\\Python").GetFiles())
        {
            if (fileInfo.Extension.ToLowerInvariant().Contains(".pdf"))
            {

                string pdfPath = fileInfo.FullName;

                Console.WriteLine("=== Extracción PDF a Lista (Parser Simple) ===");
                Console.WriteLine($"Archivo: {pdfPath}");
                Console.WriteLine();

                PdfTableExtractor extractor = new PdfTableExtractor();

                Console.WriteLine("Extrayendo registros...");
                List<RegistroVenta> ventas = extractor.ExtractVentas(pdfPath);

                ventas.ExportToMicrosoftExcel(Path.ChangeExtension(pdfPath, "xlsx"));


                Console.WriteLine($"\n========================================");
                Console.WriteLine($"Total registros extraídos: {ventas.Count}");
                Console.WriteLine();

                foreach (RegistroVenta v in ventas.Take(5))
                {
                    Console.WriteLine($"{v.No} | {v.SKU} | {v.Descripcion} | {v.Importe}");
                }
            }
        }
    }
}