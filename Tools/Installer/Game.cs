using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using System.Threading;
using System.Web.Script.Serialization;

namespace Pryors
{
    // A message that the player can read and act on.
    class SetupError : Exception { public SetupError(string text) : base(text) { } }

    static class Lang
    {
        static readonly bool Local = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName == "pt";
        public static string Of(string english, string portuguese) { return Local ? portuguese : english; }
    }

    // The published release: latest.json, next to the zip that it describes.
    class Release
    {
        public string Version, File, Sha256;
        public long Size, Unpacked;

        public static Release Parse(string json)
        {
            var map = new JavaScriptSerializer().Deserialize<Dictionary<string, object>>(json);
            var release = new Release
            {
                Version = Convert.ToString(map["version"]), File = Convert.ToString(map["file"]),
                Sha256 = Convert.ToString(map["sha256"]).ToLowerInvariant(),
                Size = Convert.ToInt64(map["size"]), Unpacked = Convert.ToInt64(map["unpacked"])
            };
            if (!Regex.IsMatch(release.Version, @"\A\d{1,5}\.\d{1,5}\.\d{1,5}\z") || !Regex.IsMatch(release.Sha256, @"\A[0-9a-f]{64}\z") ||
                !Regex.IsMatch(release.File, @"\A[A-Za-z0-9][A-Za-z0-9._-]{0,80}\.zip\z") || release.Size <= 0 || release.Unpacked <= 0)
                throw new InvalidDataException("latest.json");
            return release;
        }
    }

    // Everything that touches the disk or the network. The window only shows its progress.
    class Game
    {
        readonly string feed;
        public string Root { get; private set; }
        public Action<string, double> Report = delegate { };
        public volatile bool Cancelled;

        public readonly Migration Migration;

        public Game(string root, string source)
        {
            Migration = new Migration(this);
            MoveTo(root);
            var uri = new Uri(source.EndsWith("/") ? source : source + "/");
            if (uri.Scheme != Uri.UriSchemeHttps && !uri.IsLoopback) throw new ArgumentException("source");
            feed = uri.AbsoluteUri;
            ServicePointManager.SecurityProtocol |= SecurityProtocolType.Tls12;
        }

        public void MoveTo(string root) { Root = Path.GetFullPath(root).TrimEnd('\\'); }

        // Updates replace whole folders inside Root, so it must be empty or already ours.
        public static bool Ours(string root)
        {
            return !Directory.Exists(root) || File.Exists(Path.Combine(root, LauncherName)) || !Directory.EnumerateFileSystemEntries(root).Any();
        }

        // The folder that a choice in the window stands for: "D:\Games" becomes "D:\Games\PRYORS".
        public static string Inside(string choice)
        {
            var root = Path.GetFullPath(choice);
            // The old copy stays whole until the new game opened once, so the new one goes beside it.
            if (File.Exists(Path.Combine(root, Migration.OldLauncher))) root = Path.GetDirectoryName(root.TrimEnd('\\')) ?? root;
            return Path.GetPathRoot(root) == root || !Ours(root) ? Path.Combine(root, "PRYORS") : root;
        }

        public void Claim()
        {
            if (Root.StartsWith(@"\\"))
                throw new SetupError(Lang.Of("Choose a folder on this computer.", "Escolhe uma pasta deste computador."));
            try
            {
                if (!Ours(Root))
                    throw new SetupError(Lang.Of("That folder already has other files. Choose an empty one.", "Essa pasta já tem outros ficheiros. Escolhe uma vazia."));
                Desktop.CopyLauncher(this);
            }
            catch (Exception error)
            {
                if (!(error is UnauthorizedAccessException || error is IOException)) throw;
                throw new SetupError(Lang.Of("Windows does not allow installing in that folder. Choose another one.",
                    "O Windows não deixa instalar nessa pasta. Escolhe outra."));
            }
        }

        string At(string name) { return Path.Combine(Root, name); }
        string Folder { get { return At("game"); } }
        string Stamp { get { return At("version.txt"); } }
        public const string LauncherName = "PRYORS Launcher.exe";
        // The small Pryors.exe outside asks for Visual C++ and GameInput installers that this game does not need.
        const string Inner = @"Pryors\Binaries\Win64\Pryors.exe";
        public string Launcher { get { return At(LauncherName); } }
        public string Executable { get { return Path.Combine(Folder, Inner); } }
        public string Saved { get { return Path.Combine(Folder, @"Pryors\Saved"); } }
        public string Installed
        {
            get { return File.Exists(Executable) && File.Exists(Stamp) ? File.ReadAllText(Stamp).Trim() : null; }
        }

        public void Log(string text)
        {
            if (!File.Exists(Launcher)) return;
            try { File.AppendAllText(At("setup.log"), DateTime.Now.ToString("s") + " " + text + Environment.NewLine); }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
        }

        // Windows can briefly deny a rename while another handle is closing.
        // Retry only the rename, never the download, save copy or cleanup.
        static void MoveGame(string source, string destination)
        {
            for (int attempt = 0; ; attempt++)
            {
                try { Directory.Move(source, destination); return; }
                catch (Exception error) when (attempt < 6 &&
                    (error is IOException || error is UnauthorizedAccessException) &&
                    Directory.Exists(source) && !Directory.Exists(destination) && !File.Exists(destination))
                {
                    Thread.Sleep(50 << attempt);
                }
            }
        }

        // A power cut between the two renames leaves the previous game in "old".
        public void Recover()
        {
            if (!Directory.Exists(Folder) && Directory.Exists(At("old"))) MoveGame(At("old"), Folder);
        }

        HttpWebResponse Open(string name, long from)
        {
            var request = (HttpWebRequest)WebRequest.Create(new Uri(new Uri(feed), name));
            request.UserAgent = "Setup";
            request.Timeout = request.ReadWriteTimeout = 20000;
            if (from > 0) request.AddRange(from);
            return (HttpWebResponse)request.GetResponse();
        }

        public Release Latest()
        {
            try
            {
                using (var response = Open("latest.json", 0))
                using (var reader = new StreamReader(response.GetResponseStream()))
                {
                    var text = new char[65536];
                    return Release.Parse(new string(text, 0, reader.ReadBlock(text, 0, text.Length)));
                }
            }
            catch (Exception error)
            {
                Log("latest " + error.Message);
                throw new SetupError(Lang.Of("Could not check for the latest version. Check your Internet connection.",
                    "Não foi possível procurar a versão mais recente. Confirma a ligação à Internet."));
            }
        }

        void Step() { if (Cancelled) throw new OperationCanceledException(); }

        static string Megabytes(long value) { return (value / 1000000).ToString(CultureInfo.CurrentCulture); }

        string Download(Release release)
        {
            var folder = Directory.CreateDirectory(At("download")).FullName;
            var part = Path.Combine(folder, release.Sha256 + ".part");
            foreach (var other in Directory.GetFiles(folder))
                if (!other.Equals(part, StringComparison.OrdinalIgnoreCase)) File.Delete(other);
            var title = Lang.Of("Downloading", "A descarregar");
            for (var attempt = 1; ; ++attempt)
            {
                try
                {
                    var have = File.Exists(part) ? new FileInfo(part).Length : 0;
                    if (have > release.Size) { File.Delete(part); have = 0; }
                    if (have < release.Size) have = Fetch(release, part, have, title);
                    if (have < release.Size) throw new IOException("short download");
                    break;
                }
                catch (Exception error)
                {
                    if (error is OperationCanceledException) throw;
                    Log("download " + attempt + " " + error.Message);
                    if (attempt == 4)
                        throw new SetupError(Lang.Of("The download stopped. Try again to continue where it left off.",
                            "A transferência parou. Tenta de novo para continuar do mesmo ponto."));
                    Thread.Sleep(attempt * 1000);
                }
            }
            Report(Lang.Of("Checking the download", "A verificar a transferência"), 1);
            using (var stream = File.OpenRead(part))
            using (var sha = SHA256.Create())
                if (string.Concat(sha.ComputeHash(stream).Select(b => b.ToString("x2"))) == release.Sha256) return part;
            File.Delete(part);
            Log("hash mismatch");
            throw new SetupError(Lang.Of("The downloaded file is damaged. Try again.", "O ficheiro descarregado está danificado. Tenta de novo."));
        }

        long Fetch(Release release, string part, long have, string title)
        {
            using (var response = Open(release.File, have))
            {
                // A server that ignores the range sends the file from the start.
                if (have > 0 && response.StatusCode != HttpStatusCode.PartialContent) have = 0;
                using (var input = response.GetResponseStream())
                using (var output = new FileStream(part, have > 0 ? FileMode.Append : FileMode.Create))
                {
                    var buffer = new byte[1 << 17];
                    int count;
                    while ((count = input.Read(buffer, 0, buffer.Length)) > 0)
                    {
                        Step();
                        have += count;
                        if (have > release.Size) throw new IOException("size");
                        output.Write(buffer, 0, count);
                        Report(title + "   " + Megabytes(have) + " / " + Megabytes(release.Size) + " MB", (double)have / release.Size);
                    }
                }
            }
            return have;
        }

        void Unpack(string zip, string target)
        {
            var title = Lang.Of("Installing", "A instalar");
            using (var archive = ZipFile.OpenRead(zip))
            {
                long total = Math.Max(1, archive.Entries.Sum(e => e.Length)), done = 0;
                var buffer = new byte[1 << 17];
                foreach (var entry in archive.Entries)
                {
                    // Every path starts with one common folder, which is not kept.
                    var name = entry.FullName.Replace('/', '\\');
                    name = name.Substring(name.IndexOf('\\') + 1);
                    if (name.Length == 0 || name.EndsWith("\\")) continue;
                    var path = Path.GetFullPath(Path.Combine(target, name));
                    if (!path.StartsWith(target + "\\", StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException(name);
                    Directory.CreateDirectory(Path.GetDirectoryName(path));
                    using (var input = entry.Open())
                    using (var output = new FileStream(path, FileMode.CreateNew))
                    {
                        int count;
                        while ((count = input.Read(buffer, 0, buffer.Length)) > 0)
                        {
                            Step();
                            output.Write(buffer, 0, count);
                            done += count;
                            Report(title, (double)done / total);
                        }
                    }
                }
            }
            if (!File.Exists(Path.Combine(target, Inner))) throw new InvalidDataException(Inner);
        }

        static void CopyTree(string from, string to)
        {
            Directory.CreateDirectory(to);
            foreach (var file in Directory.GetFiles(from)) File.Copy(file, Path.Combine(to, Path.GetFileName(file)), true);
            foreach (var folder in Directory.GetDirectories(from)) CopyTree(folder, Path.Combine(to, Path.GetFileName(folder)));
        }

        public static void Erase(string folder) { if (Directory.Exists(folder)) Directory.Delete(folder, true); }

        public static bool Running(string name, string folder)
        {
            foreach (var process in Process.GetProcessesByName(name))
                using (process)
                    try { if (process.MainModule.FileName.StartsWith(folder + "\\", StringComparison.OrdinalIgnoreCase)) return true; }
                    catch (InvalidOperationException) { }
                    catch (System.ComponentModel.Win32Exception) { }
            return false;
        }

        void RequireClosed()
        {
            if (Running("Pryors", Folder) || Migration.Running) throw new SetupError(Lang.Of("Close the game and try again.", "Fecha o jogo e tenta de novo."));
        }

        public void Install(Release release)
        {
            try
            {
                Directory.CreateDirectory(Root);
                Migration.Begin();
                RequireClosed();
                Erase(At("next"));
                var part = Path.Combine(At("download"), release.Sha256 + ".part");
                var need = release.Size - (File.Exists(part) ? new FileInfo(part).Length : 0) + release.Unpacked + 200000000;
                if (new DriveInfo(Path.GetPathRoot(Root)).AvailableFreeSpace < need)
                    throw new SetupError(Lang.Of("Not enough disk space. The game needs ", "Não há espaço em disco. O jogo precisa de ") + Megabytes(need) + " MB.");
                Unpack(Download(release), At("next"));
                RequireClosed();
                // Settings and progress live inside the game folder, so the new version receives a copy.
                // The first one receives them from the copy with the old name.
                var saved = Directory.Exists(Folder) ? Saved : Migration.Saved;
                if (!Directory.Exists(Folder)) Migration.Copying();
                if (saved != null && Directory.Exists(saved)) CopyTree(saved, Path.Combine(At("next"), @"Pryors\Saved"));
                if (Directory.Exists(Folder))
                {
                    Erase(At("old"));
                    MoveGame(Folder, At("old"));
                }
                try { MoveGame(At("next"), Folder); }
                catch { Recover(); throw; }
                File.WriteAllText(Stamp, release.Version);
                Log("installed " + release.Version);
                // Leftovers do not spoil a finished installation. The next update removes them.
                try { Erase(At("old")); Erase(At("download")); }
                catch (IOException) { }
                catch (UnauthorizedAccessException) { }
            }
            catch (Exception error)
            {
                Log("install " + error.GetType().Name + " " + error.Message);
                if (error is SetupError || error is OperationCanceledException) throw;
                throw new SetupError(Lang.Of("Could not install the game. Details are in ", "Não foi possível instalar o jogo. Os detalhes estão em ") + At("setup.log"));
            }
        }

        public void Play()
        {
            Process.Start(new ProcessStartInfo(Executable) { WorkingDirectory = Folder, UseShellExecute = false }).Dispose();
        }

        // Removes only what this program creates, never the whole chosen folder.
        public void Remove()
        {
            RequireClosed();
            Migration.Retire(true);
            foreach (var name in new[] { "game", "old", "next", "download" }) Erase(At(name));
            foreach (var name in new[] { "version.txt", "setup.log", "previous.txt" }) if (File.Exists(At(name))) File.Delete(At(name));
        }
    }
}
