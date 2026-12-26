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
        const string Key = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\Pryors";

        // Where the game already is, so that a new installer updates it instead of making a second copy.
        public static string Current()
        {
            using (var key = Registry.CurrentUser.OpenSubKey(Key))
            {
                var root = key == null ? null : key.GetValue("InstallLocation") as string;
                return !string.IsNullOrEmpty(root) && File.Exists(Path.Combine(root, Game.LauncherName)) ? root : null;
            }
        }

        const string Name = "PRYORS";
        // The game was called Pryors until December 2026. Folder, registry key and launcher keep that name, so old copies still update.
        const string OldName = "Pryors";

        static string[] Shortcuts(string name)
        {
            return new[]
            {
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), name + ".lnk"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), name + ".lnk")
            };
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
            string[] names = Shortcuts(Name), old = Shortcuts(OldName);
            for (var i = 0; i < names.Length; i++)
            {
                // A shortcut the player deleted does not come back: only one that is still there changes its name.
                var renamed = File.Exists(old[i]);
                if (newShortcuts || renamed) Link(names[i], game.Launcher);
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
        }

        public static void Unregister()
        {
            foreach (var name in new[] { Name, OldName })
                foreach (var path in Shortcuts(name)) if (File.Exists(path)) File.Delete(path);
            Registry.CurrentUser.DeleteSubKeyTree(Key, false);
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
