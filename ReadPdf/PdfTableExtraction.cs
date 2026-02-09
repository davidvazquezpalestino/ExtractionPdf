using System.Diagnostics;
using System.Text.Json;

namespace ReadPdf
{
    public class PdfTableExtractor
    {
        /// <summary>
        /// Extrae tablas usando el script de Python con pdfplumber
        /// </summary>
        public List<RegistroVenta> ExtractVentas(string pdfPath)
        {
            List<RegistroVenta> ventas = new List<RegistroVenta>();

            // Ruta del script Python externo
            string scriptPath = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "table_extractorV2.py");

            // Si no existe en el directorio base, buscar en el directorio actual del proyecto
            if (!File.Exists(scriptPath))
            {
                scriptPath = "table_extractorV2.py";
            }

            if (!File.Exists(scriptPath))
            {
                Console.WriteLine("No se encontró table_extractorV2.py");
                return ventas;
            }

            Debug.WriteLine(File.ReadAllText(scriptPath));

            // Ejecutar Python con el script externo
            ProcessStartInfo processInfo = new ProcessStartInfo
            {
                FileName = "python",
                Arguments = $"\"{scriptPath}\" \"{pdfPath}\"",
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                UseShellExecute = false,
                CreateNoWindow = true,
                StandardOutputEncoding = System.Text.Encoding.UTF8
            };

            using Process process = Process.Start(processInfo);
            if (process == null)
            {
                Console.WriteLine("Error: No se pudo iniciar el proceso de Python");
                return ventas;
            }

            string output = process.StandardOutput.ReadToEnd();
            string error = process.StandardError.ReadToEnd();
            process.WaitForExit();

            if (!string.IsNullOrEmpty(error))
            {
                Console.WriteLine($"Python stderr: {error}");
            }

            // Parsear output JSON
            try
            {
                List<Dictionary<string, string>>? records = JsonSerializer.Deserialize<List<Dictionary<string, string>>>(output);

                if (records != null)
                {
                    foreach (Dictionary<string, string> record in records)
                    {
                        // Normalizar headers (remover saltos de línea)
                        Dictionary<string, string> normalizedRecord = new Dictionary<string, string>();
                        foreach (KeyValuePair<string, string> kvp in record)
                        {
                            // Normalizar nombre de columna
                            string normalizedKey = kvp.Key.Replace("\n", " ").Replace("\r", " ").Trim();

                            // Normalizar keys específicos
                            if (normalizedKey == "#Pedido /\n#OC")
                                normalizedKey = "#Pedido / #OC";

                            normalizedRecord[normalizedKey] = kvp.Value.Replace("\n", " ").Replace("\r", " ").Trim();
                        }

                        // Solo agregar registros que tienen No. válido (empieza con número)
                        string noValue = normalizedRecord.GetValueOrDefault("No.", "");
                        if (string.IsNullOrWhiteSpace(noValue) || !char.IsDigit(noValue[0]))
                        {
                            continue;
                        }

                        ventas.Add(new RegistroVenta
                        {
                            No = noValue,
                            UsuarioFinal = normalizedRecord.GetValueOrDefault("Usuario Final", ""),
                            SubID = normalizedRecord.GetValueOrDefault("SubID", ""),
                            SubIDVendor = normalizedRecord.GetValueOrDefault("Sub ID vendor", ""),
                            ObjImp = normalizedRecord.GetValueOrDefault("OBJ IMP", ""),
                            ClaveProd = normalizedRecord.GetValueOrDefault("CLAVE PROD", ""),
                            UnidadMedida = normalizedRecord.GetValueOrDefault("U. DE MEDIDA", ""),
                            SKU = normalizedRecord.GetValueOrDefault("SKU", ""),
                            Descripcion = normalizedRecord.GetValueOrDefault("DESCRIPCION", ""),
                            Orden = normalizedRecord.GetValueOrDefault("Orden", ""),
                            PedidoOC = normalizedRecord.GetValueOrDefault("#Pedido / #OC", ""),
                            FechaInicio = normalizedRecord.GetValueOrDefault("Fecha Inicio", ""),
                            FechaFin = normalizedRecord.GetValueOrDefault("Fecha Fin", ""),
                            Cantidad = normalizedRecord.GetValueOrDefault("CANT", ""),
                            PrecioUnitario = normalizedRecord.GetValueOrDefault("PRECIO UNITARIO", ""),
                            Descuento = normalizedRecord.GetValueOrDefault("DESC.", ""),
                            Duracion = normalizedRecord.GetValueOrDefault("DURACIÓN", ""),
                            PrecioNeto = normalizedRecord.GetValueOrDefault("PRECIO NETO", ""),
                            IVA = normalizedRecord.GetValueOrDefault("IVA", ""),
                            Importe = normalizedRecord.GetValueOrDefault("IMPORTE", "")
                        });
                    }
                }
            }
            catch (JsonException ex)
            {
                Console.WriteLine($"Error al parsear JSON: {ex.Message}");
            }

            Console.WriteLine($"Registros extraídos: {ventas.Count}");
            return ventas;
        }
    }
}
