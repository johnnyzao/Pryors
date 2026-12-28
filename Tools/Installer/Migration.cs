using System;
using System.Diagnostics;
using System.IO;
using System.Linq;

namespace Pryors
{
    // The game had another name until December 2026 and lived in another folder.
    // The new installer brings settings, progress and shortcuts over, and removes the old copy only after the new game opened once.
    class Migration
    {
        public static readonly string OldLauncher = Desktop.OldName + " Launcher.exe";
        static readonly string OldProcess = Desktop.OldName;
        static readonly string OldSaved = Desktop.OldName + @"\Saved";
        // The line that Unreal writes when the game finished opening.
        const string Opened = "Engine is initialized. Leaving FEngineLoop::Init()";

        readonly Game game;
        public Migration(Game game) { this.game = game; }

        string Note { get { return Path.Combine(game.Root, "previous.txt"); } }

        // The old copy of this computer, or null.
        public static string Find()
        {
            // Without registration nothing outside the chosen folder is looked at or changed.
            if (!Desktop.Active) return null;
            var listed = Desktop.OldLocation();
            foreach (var root in new[] { listed, Path.Combine(Desktop.Programs, Desktop.OldName) })
                if (!string.IsNullOrEmpty(root) && File.Exists(Path.Combine(root, OldLauncher))) return Path.GetFullPath(root).TrimEnd('\\');
            return null;
        }

        // Next to the old copy, so a player who chose another disk stays on it.
        public static string Destination()
        {
            var old = Find();
            var parent = old == null ? null : Path.GetDirectoryName(old);
            var beside = parent == null ? null : Path.Combine(parent, "PRYORS");
            return beside != null && Game.Ours(beside) ? beside : Path.Combine(Desktop.Programs, "PRYORS");
        }

        // The old copy that this installation comes from, until it is removed.
        public string Old
        {
            get { return File.Exists(Note) ? File.ReadAllText(Note).Trim() : null; }
        }

        // Before the first swap: an interrupted run must still know where the old copy is.
        public void Begin()
        {
            if (game.Installed != null) return;
            var old = Find();
            if (old != null && !old.Equals(game.Root, StringComparison.OrdinalIgnoreCase)) File.WriteAllText(Note, old);
        }

        public string Saved
        {
            get
            {
                if (Old == null) return null;
                // A power cut in the middle of an old update leaves the game in "old".
                foreach (var name in new[] { "game", "old" })
                {
                    var saved = Path.Combine(Path.Combine(Old, name), OldSaved);
                    if (Directory.Exists(saved)) return saved;
                }
                return null;
            }
        }

        // The moment of the copy: whatever changes in the old copy after it is newer progress.
        public void Copying() { if (Old != null) File.SetLastWriteTimeUtc(Note, DateTime.UtcNow); }

        public bool Running { get { return Old != null && Game.Running(OldProcess, Old); } }

        bool Proved()
        {
            var logs = Path.Combine(game.Saved, "Logs");
            if (!Directory.Exists(logs)) return false;
            foreach (var file in Directory.GetFiles(logs, "Pryors*.log"))
                using (var reader = new StreamReader(new FileStream(file, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete)))
                    for (string line; (line = reader.ReadLine()) != null;) if (line.Contains(Opened)) return true;
            return false;
        }

        // Someone who played the old copy after the change has newer progress there.
        bool PlayedLater()
        {
            var saved = Saved;
            var since = File.GetLastWriteTimeUtc(Note);
            return saved != null && Directory.EnumerateFiles(saved, "*", SearchOption.AllDirectories).Any(f => File.GetLastWriteTimeUtc(f) > since);
        }

        // Removes what the old installer created, never anything else in that folder.
        public void Retire(bool uninstalling)
        {
            var old = Old;
            if (old == null) return;
            try
            {
                if (File.Exists(Path.Combine(old, OldLauncher)))
                {
                    if (!uninstalling && !Proved() || Running) return;
                    if (PlayedLater()) { game.Log("old copy kept, it has newer progress"); return; }
                    foreach (var name in new[] { "game", "old", "next", "download" }) Game.Erase(Path.Combine(old, name));
                    // The launcher goes last: while it is there, an interrupted removal continues next time.
                    foreach (var name in new[] { "version.txt", "setup.log", OldLauncher }) File.Delete(Path.Combine(old, name));
                    if (!Directory.EnumerateFileSystemEntries(old).Any()) Directory.Delete(old);
                    game.Log("old copy removed");
                }
                File.Delete(Note);
            }
            catch (Exception error)
            {
                // The old copy only takes space. The next start tries again.
                if (!(error is IOException || error is UnauthorizedAccessException)) throw;
                game.Log("old copy " + error.Message);
            }
        }
    }
}
