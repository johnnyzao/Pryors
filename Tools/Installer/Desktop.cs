using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using Microsoft.Win32;

namespace Pryors
{
    // Shortcuts and the entry in the Windows list of installed apps, for this user only.
    static class Desktop
    {
        const string List = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\";
        // The name the game had until December 2026, as character codes. Copies installed with it still exist.
        internal static readonly string OldName = new string(new[] { (char)83, (char)104, (char)97, (char)100, (char)121, (char)112, (char)111, (char)114, (char)116 });
        const string Name = "PRYORS";

        // --sandbox: tests use a folder and a registry key of their own instead of the real ones of the player.
        public static string Sandbox;
        // False with --no-register: shortcuts, registry and the old copy are left alone.
        public static bool Active = true;
        static string Keys { get { return Sandbox == null ? List : @"Software\PRYORS-Test\" + Path.GetFileName(Sandbox) + "\\"; } }
        static string Key { get { return Keys + Name; } }
        static string OldKey { get { return Keys + OldName; } }
        static string Special(Environment.SpecialFolder folder, string fake)
        {
            return Sandbox == null ? Environment.GetFolderPath(folder) : Path.Combine(Sandbox, fake);
        }
        static string[] ShortcutFolders
        {
            get { return new[] { Special(Environment.SpecialFolder.DesktopDirectory, "Desktop"), Special(Environment.SpecialFolder.Programs, "Start") }; }
        }
        public static string Programs
        {
            get { return Path.Combine(Special(Environment.SpecialFolder.LocalApplicationData, "Local"), "Programs"); }
        }

        // Where the game already is, so that a new installer updates it instead of making a second copy.
        public static string Current()
        {
            var root = Location(Key);
            return !string.IsNullOrEmpty(root) && File.Exists(Path.Combine(root, Game.LauncherName)) ? root : null;
        }

        public static string OldLocation() { return Location(OldKey); }

        static string Location(string name)
        {
            using (var key = Registry.CurrentUser.OpenSubKey(name)) return key == null ? null : key.GetValue("InstallLocation") as string;
        }

        static string[] Shortcuts(string name)
        {
            var folders = ShortcutFolders;
            return new[] { Path.Combine(folders[0], name + ".lnk"), Path.Combine(folders[1], name + ".lnk") };
        }

        // Shortcuts that open the old copy open the new one, with the same options. The player's own names stay.
        static void Adopt(Game game, string old)
        {
            var type = Type.GetTypeFromProgID("WScript.Shell");
            var shell = Activator.CreateInstance(type);
            foreach (var folder in ShortcutFolders)
                foreach (var path in Directory.Exists(folder) ? Directory.GetFiles(folder, "*.lnk") : new string[0])
                    try
                    {
                        var link = type.InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, shell, new object[] { path });
                        Func<string, string> get = name => link.GetType().InvokeMember(name, BindingFlags.GetProperty, null, link, null) as string ?? "";
                        Action<string, string> set = (name, value) =>
                            link.GetType().InvokeMember(name, BindingFlags.SetProperty, null, link, new object[] { value });
                        var target = get("TargetPath");
                        if (!target.StartsWith(old + "\\", StringComparison.OrdinalIgnoreCase) || !target.EndsWith(".exe", StringComparison.OrdinalIgnoreCase)) continue;
                        var launcher = Path.GetFileName(target).Equals(Migration.OldLauncher, StringComparison.OrdinalIgnoreCase);
                        set("TargetPath", launcher ? game.Launcher : game.Executable);
                        set("WorkingDirectory", launcher ? game.Root : Path.GetDirectoryName(game.Executable));
                        if (get("IconLocation").StartsWith(old + "\\", StringComparison.OrdinalIgnoreCase)) set("IconLocation", game.Launcher + ",0");
                        link.GetType().InvokeMember("Save", BindingFlags.InvokeMethod, null, link, null);
                    }
                    catch (Exception error)
                    {
                        // One shortcut that Windows does not let change must not stop the installation.
                        if (!(error is TargetInvocationException || error is IOException || error is UnauthorizedAccessException)) throw;
                        game.Log("shortcut " + Path.GetFileName(path) + " " + (error.InnerException ?? error).Message);
                    }
        }

        static void Link(string path, string target)
        {
            var type = Type.GetTypeFromProgID("WScript.Shell");
            var shell = Activator.CreateInstance(type);
            var link = type.InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, shell, new object[] { path });
            Action<string, string> set = (name, value) =>
                link.GetType().InvokeMember(name, BindingFlags.SetProperty, null, link, new object[] { value });
            set("TargetPath", target);
            set("WorkingDirectory", Path.GetDirectoryName(target));
            link.GetType().InvokeMember("Save", BindingFlags.InvokeMethod, null, link, null);
        }

        // Keeps this program next to the game. A newer installer replaces the launcher.
        public static void CopyLauncher(Game game)
        {
            var self = Assembly.GetExecutingAssembly().Location;
            if (self.Equals(game.Launcher, StringComparison.OrdinalIgnoreCase)) return;
            Directory.CreateDirectory(game.Root);
            File.Copy(self, game.Launcher, true);
        }

        public static void Register(Game game, bool newShortcuts)
        {
            var previous = game.Migration.Old;
            if (previous != null) Adopt(game, previous);
            string[] names = Shortcuts(Name), old = Shortcuts(OldName);
            for (var i = 0; i < names.Length; i++)
            {
                // A shortcut the player deleted does not come back: only one that is still there changes its name.
                var renamed = File.Exists(old[i]);
                // The desktop of someone who already played stays as it is. The Start menu always gets its entry.
                if (renamed || (previous == null ? newShortcuts : i == 1)) Link(names[i], game.Launcher);
                if (renamed) File.Delete(old[i]);
            }
            using (var key = Registry.CurrentUser.CreateSubKey(Key))
            {
                key.SetValue("DisplayName", Name);
                key.SetValue("DisplayVersion", game.Installed ?? "");
                key.SetValue("DisplayIcon", game.Launcher);
                key.SetValue("InstallLocation", game.Root);
                key.SetValue("UninstallString", "\"" + game.Launcher + "\" --uninstall");
                key.SetValue("NoModify", 1);
                key.SetValue("NoRepair", 1);
            }
            // Last: until here, an interrupted run can still find the old copy by its key.
            if (previous != null) Registry.CurrentUser.DeleteSubKeyTree(OldKey, false);
        }

        public static void Unregister()
        {
            foreach (var name in new[] { Name, OldName })
                foreach (var path in Shortcuts(name)) if (File.Exists(path)) File.Delete(path);
            Registry.CurrentUser.DeleteSubKeyTree(Key, false);
            Registry.CurrentUser.DeleteSubKeyTree(OldKey, false);
        }

        // A running program cannot delete itself, so the command prompt does it after a short wait.
        public static void DeleteLauncher(Game game)
        {
            if (!File.Exists(game.Launcher)) return;
            var command = "/d /c ping -n 3 127.0.0.1 >nul & del /f /q \"" + game.Launcher + "\" & rd \"" + game.Root + "\"";
            Process.Start(new ProcessStartInfo("cmd.exe", command)
            {
                CreateNoWindow = true, UseShellExecute = false, WorkingDirectory = Path.GetTempPath()
            }).Dispose();
        }
    }
}
