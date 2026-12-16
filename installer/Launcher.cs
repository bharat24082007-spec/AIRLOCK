using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;

[assembly: AssemblyTitle("AIRLOCK LAUNCHPAD")]
[assembly: AssemblyDescription("AIRLOCK experimental desktop launcher")]
[assembly: AssemblyVersion("0.16.0.0")]
[assembly: AssemblyFileVersion("0.16.0.0")]

internal static class Launcher
{
    private const string SetupMutex = @"Local\AIRLOCK.LAUNCHPAD.SETUP";
    private const string DesktopMutex = @"Local\AIRLOCK.LAUNCHPAD.DESKTOP";
    private const string BrowserMutex = @"Local\AIRLOCK.LAUNCHPAD.BROWSER";
    private const string MaintenanceMutex = @"Local\AIRLOCK.LAUNCHPAD.MAINTENANCE";
    private const string Caller = "chrome-extension://nbdhakpclohjibjoenceeobmlnocbhap/";
    private const uint ErrorIcon = 0x10;
    private static readonly Regex Release = new Regex(@"\Ar-[a-f0-9]{24}\z");
    private static readonly string[] EnvironmentKeys = {
        "SystemRoot", "WINDIR", "SystemDrive", "LOCALAPPDATA", "USERPROFILE",
        "TEMP", "TMP", "ProgramFiles", "ProgramFiles(x86)"
    };

    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    private static extern int MessageBox(IntPtr owner, string text, string title, uint flags);

    private static int Message(string text, uint flags)
    {
        return MessageBox(IntPtr.Zero, text, "AIRLOCK LAUNCHPAD", flags);
    }

    private static bool Exists(string name)
    {
        Mutex handle;
        if (!Mutex.TryOpenExisting(name, out handle)) return false;
        handle.Dispose();
        return true;
    }

    private static string Plain(string path, bool directory)
    {
        FileAttributes flags = File.GetAttributes(path);
        if ((flags & FileAttributes.ReparsePoint) != 0 ||
            ((flags & FileAttributes.Directory) != 0) != directory)
            throw new IOException("An installed AIRLOCK path is redirected or has the wrong type.");
        return path;
    }

    private static string ActiveRelease(string root)
    {
        string selection = Plain(Path.Combine(root, "release-selection.txt"), false);
        string active;
        using (var stream = new FileStream(selection, FileMode.Open, FileAccess.Read, FileShare.Read | FileShare.Delete))
        using (var reader = new StreamReader(stream))
        {
            if (stream.Length > 128) throw new IOException("The release selection is invalid.");
            active = reader.ReadLine();
            string previous = reader.ReadLine();
            if (!Release.IsMatch(active ?? "") ||
                !(previous == "-" || Release.IsMatch(previous ?? "") && previous != active) ||
                reader.ReadLine() != null)
                throw new IOException("The release selection is invalid.");
        }
        string releases = Plain(Path.Combine(root, "releases"), true);
        return Plain(Path.Combine(releases, active), true);
    }

    private static int Run(string release, string folder, string script, string arguments, bool console, bool relay = false)
    {
        string python = Plain(Path.Combine(release, "python"), true);
        string program = Plain(Path.Combine(python, console ? "python.exe" : "pythonw.exe"), false);
        var info = FileVersionInfo.GetVersionInfo(program);
        if (info.ProductVersion != "3.12.16")
            throw new IOException("The private Python runtime has an incompatible version.");
        string moduleFolder = Plain(Path.Combine(release, folder), true);
        string entry = Plain(Path.Combine(moduleFolder, script), false);
        var start = new ProcessStartInfo(program, "-I -B \"" + entry + "\"" + arguments) {
            WorkingDirectory = release,
            UseShellExecute = false,
            CreateNoWindow = true,
            RedirectStandardInput = relay,
            RedirectStandardOutput = relay
        };
        var values = new Dictionary<string, string>();
        foreach (string key in EnvironmentKeys)
        {
            string value = Environment.GetEnvironmentVariable(key);
            if (value != null) values.Add(key, value);
        }
        values["PATH"] = Environment.SystemDirectory;
        start.EnvironmentVariables.Clear();
        foreach (var value in values) start.EnvironmentVariables.Add(value.Key, value.Value);
        using (Process child = Process.Start(start))
        {
            if (relay) return Relay(child);
            child.WaitForExit();
            return child.ExitCode;
        }
    }

    private static int Relay(Process child)
    {
        using (Stream input = Console.OpenStandardInput())
        using (Stream output = Console.OpenStandardOutput())
        {
            Task.Factory.StartNew(() => {
                try { Forward(input, child.StandardInput.BaseStream); }
                catch (IOException) { }
                catch (ObjectDisposedException) { }
                finally { child.StandardInput.Close(); }
            }, CancellationToken.None, TaskCreationOptions.LongRunning, TaskScheduler.Default);
            try
            {
                Forward(child.StandardOutput.BaseStream, output);
                child.WaitForExit();
                return child.ExitCode;
            }
            finally
            {
                if (!child.HasExited) child.Kill();
            }
        }
    }

    private static void Forward(Stream incoming, Stream outgoing)
    {
        byte[] buffer = new byte[8192];
        int count;
        while ((count = incoming.Read(buffer, 0, buffer.Length)) != 0)
        {
            outgoing.Write(buffer, 0, count);
            outgoing.Flush();
        }
    }

    private static int Start(string[] args, string root, string role)
    {
        bool nativeHost = role == "AIRLOCK-Paste" || role == "AIRLOCK-Files";
        bool uninstall = !nativeHost && (args.Length == 1 || args.Length == 2) &&
            args[0] == "--uninstall" && (args.Length == 1 || args[1] == "--remove-data");
        bool rollback = !nativeHost && args.Length == 1 && args[0] == "--rollback";
        if (nativeHost && (args.Length < 1 || args.Length > 2 || args[0] != Caller)) return 2;
        if (!nativeHost && !uninstall && !rollback &&
            !(args.Length == 0 || args.Length == 1 && args[0] == "--expo")) return 2;
        string gate = nativeHost ? BrowserMutex : rollback || uninstall ? MaintenanceMutex : DesktopMutex;
        bool first;
        using (var activity = new Mutex(false, gate, out first))
        {
            bool busy = (!nativeHost && !first) ||
                (!uninstall && Exists(SetupMutex)) ||
                (!rollback && !uninstall && Exists(MaintenanceMutex)) ||
                ((rollback || uninstall) && (Exists(DesktopMutex) || Exists(BrowserMutex)));
            if (busy)
            {
                if (!nativeHost && !uninstall)
                    Message("Close AIRLOCK and its browser extension connections, then retry.", ErrorIcon);
                return 3;
            }
            if (rollback && Message("Restore the previous compatible release after repeating its readiness checks?",
                0x24 | 0x100) != 6) return 0;
            if (uninstall && !File.Exists(Path.Combine(root, "release-selection.txt"))) return 0;
            string release = ActiveRelease(root);
            if (nativeHost)
                return role == "AIRLOCK-Paste"
                    ? Run(release, "engine", "host.py", " " + Caller, true, true)
                    : Run(release, "xray", "gateway_host.py", " " + Caller, true, true);
            if (uninstall)
                return Run(release, "installer", "deploy.py", args.Length == 2 ? " uninstall remove-data" : " uninstall", true);
            if (rollback)
            {
                int code = Run(release, "installer", "deploy.py", " rollback", true);
                Message(code == 0 ? "The previous release is ready. Open AIRLOCK again."
                    : "Rollback failed. The current release remains selected. See the installation guide.",
                    code == 0 ? 0x40u : ErrorIcon);
                return code;
            }
            int result = Run(release, "desktop", "main.py", args.Length == 0 ? "" : " --expo", false);
            if (result != 0) Message("The desktop could not start. Run the AIRLOCK installer again to repair the private runtime.", ErrorIcon);
            return result;
        }
    }

    [STAThread]
    private static int Main(string[] args)
    {
        string program = Assembly.GetExecutingAssembly().Location;
        string role = Path.GetFileNameWithoutExtension(program);
        try
        {
            if (role != "AIRLOCK" && role != "AIRLOCK-Paste" && role != "AIRLOCK-Files") return 2;
            string root = Plain(Path.GetDirectoryName(program), true);
            Plain(program, false);
            if (role == "AIRLOCK" && args.Length == 1 && args[0] == "--setup-complete")
            {
                var wait = Stopwatch.StartNew();
                while (Exists(SetupMutex) && wait.Elapsed.TotalSeconds < 15) Thread.Sleep(100);
                args = new string[0];
            }
            return Start(args, root, role);
        }
        catch (Exception error)
        {
            if (role == "AIRLOCK")
                Message(error.Message + "\n\nClose AIRLOCK and run the installer again to repair this installation.", ErrorIcon);
            return 1;
        }
    }
}
