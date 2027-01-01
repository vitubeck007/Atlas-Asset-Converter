using System;
using System.IO;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Text;

// Only used inside Setup's temporary directory. The manifest is embedded at build time.
internal static class Prepare
{
    static void Extract(string name, string destination, string expected)
    {
        using (var input = File.OpenRead(name))
        using (var sha = SHA256.Create()) {
            string digest = BitConverter.ToString(sha.ComputeHash(input)).Replace("-", "");
            if (!String.Equals(digest, expected, StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException(name);
            input.Position = 0;
            using (var archive = new ZipArchive(input, ZipArchiveMode.Read))
                archive.ExtractToDirectory(destination);
        }
    }

    static int Main()
    {
        try {
            Directory.SetCurrentDirectory(AppDomain.CurrentDomain.BaseDirectory);
            using (var stream = typeof(Prepare).Assembly.GetManifestResourceStream("dependencies"))
            using (var reader = new StreamReader(stream, Encoding.UTF8)) {
                string line;
                while ((line = reader.ReadLine()) != null) {
                    var fields = line.Split('\t');
                    string name = Path.GetFileName(new Uri(fields[2]).LocalPath);
                    string destination = name.EndsWith(".whl") ? @"runtime\Lib\site-packages" : "runtime";
                    Extract(name, destination, fields[1]);
                }
            }
            return 0;
        }
        catch (Exception error) {
            Console.Error.WriteLine(error.Message);
            return 1;
        }
    }
}
