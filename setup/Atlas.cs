using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;
using System.Reflection;

[assembly: AssemblyTitle("Atlas Asset Converter")]
[assembly: AssemblyProduct("Atlas Asset Converter")]
[assembly: AssemblyVersion("0.5.0.0")]

internal static class Atlas
{
    [STAThread]
    static int Main(string[] args)
    {
        var root = AppDomain.CurrentDomain.BaseDirectory;
        var start = new ProcessStartInfo {
            FileName = Path.Combine(root, "runtime", "python.exe"),
            WorkingDirectory = root,
            UseShellExecute = false,
            Arguments = "-I -B \"start_atlas.py\""
        };
        if (Array.IndexOf(args, "--sem-navegador") >= 0)
            start.Arguments += " --sem-navegador";
        try {
            using (var running = new System.Threading.Mutex(false, "AtlasAssetConverterRunning"))
            using (var app = Process.Start(start)) {
                app.WaitForExit();
                if (app.ExitCode == 0) return 0;
            }
        }
        catch (System.ComponentModel.Win32Exception) { }
        if (args.Length == 0)
            MessageBox.Show("Close any other Atlas session and try again. If needed, run Setup to repair Atlas.\n\n" +
                            "Feche outras sessões do Atlas e tente novamente. Se necessário, use o instalador para reparar o Atlas.",
                            "Atlas", MessageBoxButtons.OK, MessageBoxIcon.Warning);
        return 1;
    }
}
