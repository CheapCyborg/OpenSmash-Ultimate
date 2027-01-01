using System.Reflection;
using Avalonia.Controls;
using Avalonia.Headless;
using Avalonia.Input;
using OpenSmash;
using OpenSmash.Core;
using OpenSmash.Launcher;
using OpenSmash.Visuals;

// Settings against files that are not as the launcher or the game leaves them: edited by hand, by another version or another
// program, twice the same key, out of range, not to be written, changed while a row is open. Everything is looked at before
// the first fault is reported (--option-edges runs only this).
static class OptionEdgeChecks
{
    const BindingFlags Any = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
    static readonly List<string> Failed = [];
    static void Check(bool ok, string message, string found = "") { Console.WriteLine((ok ? "PASS " : "FAIL ") + message + (ok || found == "" ? "" : "   (" + found + ")")); if (!ok) Failed.Add(message); }

    // An install of its own whose settings files are under config/, with the launcher open on it.
    internal sealed class Place : IDisposable   // (RowStateChecks.cs too)
    {
        public readonly string Root, Config; public MainWindow Window = null!; public ClassicSurface S => Window.Surface;
        public Place(string temporary, string name, params (string File, string Text)[] files)
        {
            Root = Path.Combine(temporary, "edge-" + name); Config = Path.Combine(Root, "config");
            foreach (string folder in new[] { "engine", "tools", "config" }) Directory.CreateDirectory(Path.Combine(Root, folder));
            File.WriteAllText(Path.Combine(Root, "tools", "os_mods.py"), ""); File.WriteAllText(At("version.ini"), "version = 1");
            string exe = new Project(Root, Project.CurrentPlatform).GameExecutable; Directory.CreateDirectory(Path.GetDirectoryName(exe)!); File.WriteAllText(exe, "synthetic fixture");
            SavedSettings.Set(Root, "online.server", "auto");
            foreach (var (file, text) in files) Put(file, text);
            Open();
        }
        public void Open() { Window?.Close(); Window = new MainWindow([], Root, enableBackgroundActions: false); Window.Show(); Window.Width = 1280; Window.Height = 720; S.FrozenTime = 5; S.Navigate("settings"); Frame(); }
        public string At(string file) => Path.Combine(Config, file);
        public string Text(string file) => File.Exists(At(file)) ? File.ReadAllText(At(file)) : "";
        public string Display => SavedFile.Display(Root);
        public string Saved(string name) => SavedSettings.Get(Root, name) ?? "";
        public string this[string key] => S.GetSetting(key);
        public object Get(string name) => typeof(ClassicSurface).GetField(name, Any)!.GetValue(S)!;
        public object? Call(string name, params object?[] with) => typeof(ClassicSurface).GetMethod(name, Any)!.Invoke(S, with);
        object[] Rows => ((Array)Get("_settings")).Cast<object>().ToArray();
        static T Of<T>(object row, string name) => (T)row.GetType().GetField(name)!.GetValue(row)!;
        public object Row(string key) => Rows.Single(r => Of<string>(r, "Key") == key);
        public string[] Values(string key) => Of<string[]>(Row(key), "Values");
        public string[] Labels(string key) => Of<string[]>(Row(key), "Labels");
        public string Shown(string key) => (string)Call("ShownValue", Row(key))!;
        public bool On(string key) => (bool)Call("SwitchedOn", Row(key))!;
        public void Frame() { S.FrozenTime += 1; S.InvalidateVisual(); using (Window.CaptureRenderedFrame()) { } }
        public void Tab(string name) { S.Activate("tab:" + ((Array)Get("_settingsTabs")).Cast<object>().ToList().FindIndex(t => Of<string>(t, "Name") == name)); Frame(); }
        public void OpenRow(string key) { S.Activate("set:" + Array.IndexOf(Rows, Row(key))); Frame(); }
        public void Press(PhysicalKey key) { Window.KeyPressQwerty(key, RawInputModifiers.None); Frame(); }
        public TextBox Box => (TextBox)Get("_settingEdit");
        public string Prompt => S.HasPrompt ? "asked" : "";
        // (as another program does: later than anything the launcher wrote)
        int _later; public void Outside(string file, string text) => File.SetLastWriteTimeUtc(Put(file, text), DateTime.UtcNow.AddSeconds(5 + _later++));
        public void OutsideDisplay(string text) => Outside("display", text);
        // ("display": SavedFile.cs; "online.name": that setting; else a file of config/)
        string Put(string what, string text)
        {
            if (what == "display") SavedFile.SetDisplay(Root, text); else if (SavedSettings.Names.Contains(what)) SavedSettings.Set(Root, what, text); else { File.WriteAllText(At(what), text); return At(what); }
            return SavedFile.At(Root);
        }
        public void Shot(string name)
        {
            if (Environment.GetEnvironmentVariable("OPENSMASH_TEST_SCREENSHOT") is not { } to) return;
            S.FrozenTime += 1; S.InvalidateVisual(); Directory.CreateDirectory(Path.GetDirectoryName(to)!);
            using var frame = Window.CaptureRenderedFrame(); frame!.Save(Path.Combine(Path.GetDirectoryName(to)!, name + ".png"));
        }
        public void Dispose() => Window.Close();
    }

    public static void Run(string temporary)
    {
        Environment.SetEnvironmentVariable("SSBU_UI_LANGUAGE", null); Failed.Clear();
        foreach (var part in new Action<string>[] { AsTheGame, Healthy, OwnValues, Twice, Shapes, Texts, NotWritten, ChangedOutside, PutBack, NoFolder, RoundTrip })
            try { part(temporary); } catch (Exception e) { Check(false, part.Method.Name + " ended early", (e.InnerException ?? e).ToString()); }
        UiLocale.Select("en");
        if (Failed.Count > 0) throw new Exception($"FAIL {Failed.Count} of the options' edge cases:\n" + string.Join("\n", Failed));
    }

    // What a hand-written value shows as is what the game does with it (engine/gfx/common/gpu_display.c, ipc_audio.c), and reading writes nothing.
    static void AsTheGame(string temporary)
    {
        var cases = new (string Line, string Key, string Is)[]
        {
            ("window = banana", "window", "windowed"), ("window = Borderless", "window", "borderless"), ("window =", "window", "windowed"), ("window = fullscreen   ", "window", "fullscreen"),
            ("pacing = VRR", "pacing", "vrr"), ("pacing = 60", "pacing", "clock"),
            ("volume = 900", "volume", "100"), ("volume = -5", "volume", "100"), ("volume =", "volume", "100"), ("volume = loud", "volume", "100"), ("volume = 007", "volume", "7"), ("volume = 33", "volume", "33"), ("volume = 99999999999", "volume", "100"),
            ("overlay = 2", "overlay", "2"), ("overlay = 3", "overlay", "1"), ("overlay = 1", "overlay", "1"), ("window = windowed", "overlay", "1"), ("overlay = on", "overlay", "0"), ("overlay =", "overlay", "0"), ("hide_cursor = 01", "hide_cursor", "1"), ("net_ping = -1", "net_ping", "1"),
            ("render_scale = AUTO", "render_scale", "auto"), ("render_scale = 2.0", "render_scale", "2"), ("render_scale = banana", "render_scale", "1"), ("render_scale = 9", "render_scale", "1"), ("render_scale = 1.25", "render_scale", "1.25"), ("render_scale =", "render_scale", "1"),
            ("aspect = AUTO", "aspect", "auto"), ("aspect = banana", "aspect", "16:9"), ("aspect =", "aspect", "16:9"), ("aspect = 4:3", "aspect", "16:9"), ("aspect = 24:10", "aspect", "24:10"),
            ("gpu =", "gpu", "auto"), ("gpu = WARP", "gpu", "warp"), ("gpu = Synthetic Card 9000", "gpu", "Synthetic Card 9000"),
            ("renderer = banana", "renderer", "auto"), ("renderer = Vulkan", "renderer", "vulkan"),
            ("width = 10\nheight = 10", "window_size", "320x180"), ("width = banana\nheight = 720", "window_size", "320x720"), ("width = 1000\nheight = 700", "window_size", "1000x700"),
            ("menu_language = klingon", "ui_language", "en"), ("menu_language = DE", "ui_language", "de"), ("menu_language =", "ui_language", "auto"),
            ("language = klingon", "language", "klingon"),
        };
        using var p = new Place(temporary, "game");
        foreach (var (line, key, @is) in cases)
        {
            p.OutsideDisplay(line + "\n"); p.S.ReloadSettingsIfChanged(); string was = p[key]; bool listed = key is "volume" || p.Values(key).Contains(was);
            foreach (string tab in new[] { "Game", "Display & Graphics", "Online" }) p.Tab(tab);
            p.S.Navigate("play"); p.S.ValidateSettingsForPlay();
            Check(was == @is && listed, $"'{line.Replace("\n", ", ")}' shows as {@is}", was + (listed ? "" : ", not in its list"));
            if (p.Display != line + "\n") Check(false, $"'{line}' is not rewritten by looking at it", p.Display);
            p.S.Navigate("settings");
        }
        p.OutsideDisplay("window = banana\nvolume = 900\nwidth = 1000\nheight = 700\nrender_scale = 1.25\noverlay = 2\naspect = 24:10\n"); p.S.ReloadSettingsIfChanged(); p.Tab("Display & Graphics"); p.Shot("odd-values");
        p.Outside("online.delay", "banana"); p.Outside("online.max_ping", "63"); p.Outside("controllers.ini", "[general]\nkeyboard_player = 12\n"); p.S.ReloadSettingsIfChanged();
        Check(p["max_ping"] == "75", "a max ping between two steps shows as the game takes it", p["max_ping"]);
        Check(p["online_delay"] == "auto" && p["keyboard_player"] == "0", "an input delay and a keyboard player that are none show as the game takes them", p["online_delay"] + ", " + p["keyboard_player"]);
        UiLocale.Select("en");
    }

    // Healthy files, and every page looked at: not one byte of them changes, and no file is made.
    static void Healthy(string temporary)
    {
        using var p = new Place(temporary, "healthy", ("display", "; mine\nwindow = borderless\nvolume = 40\n\nview = wide\n"), ("controllers.ini", "[general]\nkeyboard_player = 2\n"),
            ("online.name", "Synthetic"), ("online.direct", "on"), ("online.delay", "3"), ("launcher.ini", "[opensmash]\nwindow_width = 1280\n"));
        Dictionary<string, string> All() => Directory.GetFiles(p.Config).ToDictionary(f => Path.GetFileName(f), f => Convert.ToHexString(File.ReadAllBytes(f)) + File.GetLastWriteTimeUtc(f).Ticks);
        var before = All();
        for (int t = 0; t < ((Array)p.Get("_settingsTabs")).Length; t++) { p.S.Activate("tab:" + t); p.Frame(); }
        foreach (var (tab, row) in new[] { ("Game", "language"), ("Display & Graphics", "window_size"), ("Online", "region") }) { p.Tab(tab); p.OpenRow(row); p.Press(PhysicalKey.Escape); }
        p.Tab("Online"); p.OpenRow("name"); p.S.Focus(); p.Frame();
        foreach (string tab in new[] { "Game", "Display & Graphics", "Online", "Privacy" }) { p.Tab(tab); p.Shot("healthy-" + tab.Split(' ')[0].ToLowerInvariant()); }
        p.S.Navigate("play"); p.S.ValidateSettingsForPlay();
        var now = All(); Check(now.Count == before.Count && now.All(f => before.GetValueOrDefault(f.Key) == f.Value), "healthy files: every page, list and text box opened and left writes nothing", string.Join(", ", now.Where(f => before.GetValueOrDefault(f.Key) != f.Value).Select(f => f.Key)));
        Check(p.Shown("window") == "Borderless" && p.Labels("window_size").Length == SettingDefaults.Choices["window_size"].Length && p.Labels("render_scale").Length == 5 && p.Labels("aspect").Length == 4 && p.Labels("gpu").Length == 2, "healthy files: the lists have their own choices and no more");
        Check(p.Prompt == "", "healthy files: nothing is said");
    }

    // A valid value the list does not offer: shown, first or last in its list, kept when another row is changed.
    static void OwnValues(string temporary)
    {
        using var p = new Place(temporary, "own", ("display", "width = 1000\nheight = 700\nrender_scale = 1.25\naspect = 24:10\nlanguage = xx\n"));
        p.S.ChangeSetting("overlay", "0"); string text = p.Display;
        Check(text == "language = xx\nwidth = 1000\nheight = 700\nrender_scale = 1.25\naspect = 24:10\noverlay = 0\n", "a size, scale, shape and language of one's own stay when another row is changed", text);
        Check(p.Shown("window_size") == "1000 × 700" && p.Shown("render_scale") == "1.25" && p.Shown("aspect") == "24:10" && p.Shown("language") == "xx", "and their rows show them");
        p.S.ChangeSetting("window_size", "1920x1080"); p.S.ChangeSetting("window_size", "1000x700"); Check(p.Display.Contains("\nwidth = 1000\nheight = 700\n"), "a size of one's own can be gone back to");
    }

    // The same key twice (two files pasted together): the first counts, here and in the game (engine/core/saved.c), so the row shows that one.
    static void Twice(string temporary)
    {
        using var p = new Place(temporary, "twice", ("display", "window = borderless\npacing = clock\nvolume = 20\nwindow = fullscreen\npacing = vrr\nvolume = 60\n"), ("controllers.ini", "[general]\nkeyboard_player = 1\nkeyboard_player = 3\n"));
        Check(p["window"] == "borderless" && p["pacing"] == "clock" && p["volume"] == "20", "a key twice: the row shows the first one, as the game plays", p["window"] + ", " + p["pacing"] + ", " + p["volume"]);
        Check(p["keyboard_player"] == "3", "a key twice: controllers.ini's last", p["keyboard_player"]);
        p.S.ChangeSetting("window", "windowed"); p.S.ChangeSetting("volume", "80"); p.S.ChangeSetting("pacing", "display");
        Check(p.Display == "window = windowed\npacing = display\nwindow = fullscreen\npacing = vrr\nvolume = 80\nvolume = 60\n", "a key twice: the one that counts is changed", p.Display);
        p.Open(); Check(p["window"] == "windowed" && p["volume"] == "80", "a key twice: the change is there after a restart", p["window"] + ", " + p["volume"]);
    }

    // The file itself: with a BOM, CRLF, empty, keys in capitals.
    static void Shapes(string temporary)
    {
        using var p = new Place(temporary, "shapes");
        File.WriteAllBytes(SavedFile.At(p.Root), [0xEF, 0xBB, 0xBF, .. "[display]\r\nwindow = borderless\r\n[audio]\r\nvolume = 40  \r\n[online]\r\nserver = auto\r\n"u8]); p.Open();
        Check(p["window"] == "borderless" && p["volume"] == "40", "a file with a BOM and CRLF is read");
        p.S.ChangeSetting("volume", "45"); Check(File.ReadAllText(SavedFile.At(p.Root)) == "[display]\r\nwindow = borderless\r\n[audio]\r\nvolume = 45\r\n[online]\r\nserver = auto\r\n", "and keeps its line ends", p.Display);
        SavedFile.SetDisplay(p.Root, ""); p.Outside("online.server", ""); p.Open();
        Check(p["window"] == "windowed" && p["lobby"] == "auto" && p.Display == "", "an empty file is the defaults, and stays empty");
        p.S.ChangeSetting("window", "fullscreen"); Check(p.Display.Trim() == "window = fullscreen", "an empty file takes a change", p.Display);
        SavedFile.SetDisplay(p.Root, "window = borderless\nWIDTH = 1920\nHeight = 1080\n"); p.Open();
        Check(p["window"] == "borderless" && p["window_size"] == "1920x1080", "keys in capitals: read as the game reads them", p["window"] + ", " + p["window_size"]);
        p.S.ChangeSetting("window", "fullscreen"); p.S.ChangeSetting("window_size", "1280x720"); p.S.ChangeSetting("overlay", "0");
        Check(p.Display == "window = fullscreen\nWIDTH = 1280\nHeight = 720\noverlay = 0\n", "and changed where they are", p.Display);
    }

    // What is typed comes back as it was shown: the row never shows something else than the file has.
    static void Texts(string temporary)
    {
        using var p = new Place(temporary, "texts");
        void Same(string key, string typed, string what) { p.S.ChangeSetting(key, typed); string shown = p[key]; p.Open(); Check(p[key] == shown, what, $"'{typed}' was shown as '{shown}', after a restart '{p[key]}'"); }
        Same("name", "Synthetic ; name # 1", "a name with ; and # in it is kept"); Same("name", "#1 Synthetic", "a name that starts with # is kept as it is shown (such a line is a comment)");
        Same("name", "## 2", "and again"); Check(File.ReadAllLines(SavedFile.At(p.Root)).Count(l => l.Contains("Synthetic")) == 0, "no line of an earlier name is left in the file", p.Saved("online.name")); Same("name", "ピカチュウ é", "a name in other letters is kept"); Same("name", "", "no name is kept");
        string longer = new('N', 40); p.Outside("online.name", longer); p.Open(); p.Tab("Online"); p.OpenRow("name"); int most = p.Box.MaxLength; p.S.Focus(); p.Frame();
        Check(most == 32 && p.Saved("online.name") == longer, "a name has room for the 32 letters the game keeps, and a longer one in the file is not cut by looking at it", most + " " + p.Saved("online.name"));
        p.S.ChangeSetting("lobby", "private"); Same("code", "my secret code", "a lobby code with spaces is shown as it is saved");
        p.S.ChangeSetting("lobby", "custom"); Same("server", "10.0.0.2:39420", "a server is kept"); Same("code", "a b", "and its code");
    }

    // A file that cannot be written: said once, the row goes back to what is saved, the other files can still be changed, and Play is not held up.
    static void NotWritten(string temporary)
    {
        using var p = new Place(temporary, "unwritten", ("display", "window = borderless\n"));
        string blocker = SavedFile.At(p.Root) + ".tmp"; Directory.CreateDirectory(blocker);   // (nothing can be saved beside it, whoever runs this)
        p.S.ChangeSetting("window", "fullscreen"); Check(p.Prompt == "asked", "a change that cannot be saved is said"); p.S.Activate("modal:yes");
        Check(p["window"] == "borderless", "and its row goes back to what is saved", p["window"]);
        p.S.ChangeSetting("keyboard_player", "2"); Check(p.Text("controllers.ini").Contains("keyboard_player = 2") && p.Prompt == "", "a controller setting can still be changed while settings.ini cannot", p.Text("controllers.ini") + " " + p.Prompt); if (p.Prompt != "") p.S.Activate("modal:yes");
        Check(p.S.ValidateSettingsForPlay(), "and Play is not held up by it"); if (p.Prompt != "") p.S.Activate("modal:yes");
        p.S.ChangeSetting("lobby", "private"); p.S.ChangeSetting("volume", "10"); p.S.Activate("modal:yes"); Check(p["lobby"] == "private", "a private lobby still without its code stays through it", p["lobby"]);
        Directory.Delete(blocker); p.S.ChangeSetting("window", "windowed"); Check(p.Display.Contains("window = windowed") && p.Prompt == "", "once it can be saved, it is");
        // held for a moment, as a virus scanner or a backup does
        // (let go when the second try has failed, not after a time: a slow machine had used up its tries before that)
        Directory.CreateDirectory(blocker); int here = Environment.CurrentManagedThreadId; var refused = new HashSet<Exception>(ReferenceEqualityComparer.Instance);
        void Refused(object? _, System.Runtime.ExceptionServices.FirstChanceExceptionEventArgs e)
        {   // (a try is refused twice: its file is not written, and not deleted. The third refusal is the second try's first)
            if (Environment.CurrentManagedThreadId == here && e.Exception is IOException or UnauthorizedAccessException && e.Exception.Message.Contains("settings.ini.tmp") && refused.Add(e.Exception) && refused.Count == 3) Directory.Delete(blocker);
        }
        AppDomain.CurrentDomain.FirstChanceException += Refused; try { p.S.ChangeSetting("window", "fullscreen"); } finally { AppDomain.CurrentDomain.FirstChanceException -= Refused; }
        Check(refused.Count == 3 && !Directory.Exists(blocker), "a file was held for the first two tries", refused.Count + " refusals"); if (Directory.Exists(blocker)) Directory.Delete(blocker);
        Check(p.Display.Contains("window = fullscreen") && p.Prompt == "", "a file held for a moment is saved all the same, and nothing is said"); if (p.Prompt != "") p.S.Activate("modal:yes");
        string wall = p.At("wall.ini"); Directory.CreateDirectory(wall); try { IniFile.Set(wall, "", "a", "1"); Check(false, "a save over a folder fails"); } catch (Exception e) when (e is IOException or UnauthorizedAccessException) { }
        Check(!File.Exists(wall + ".tmp"), "a save that fails leaves no .tmp file");
        // read-only: known at once, not waited for (three waits are 90 ms; the quickest of five, so that a busy PC does not count)
        double Quickest(string setting) { double least = double.MaxValue; for (int i = 0; i < 5; i++) { var clock = System.Diagnostics.Stopwatch.StartNew(); p.S.ChangeSetting("window", setting); least = Math.Min(least, clock.Elapsed.TotalMilliseconds); if (p.Prompt == "asked") p.S.Activate("modal:yes"); else least = double.MaxValue; } return least; }
        Directory.CreateDirectory(blocker); File.SetAttributes(SavedFile.At(p.Root), FileAttributes.ReadOnly);   // (the folder in its way: on Linux and macOS the file alone would be replaced)
        double took = Quickest("windowed"); Check(took < 90 && p["window"] == "fullscreen", "a read-only file: said at once each time, and the row goes back", took + " ms, " + p["window"]);
        File.SetAttributes(SavedFile.At(p.Root), FileAttributes.Normal); Directory.Delete(blocker);
        if (!OperatingSystem.IsWindows())
        {
            var mode = File.GetUnixFileMode(p.Config); File.SetUnixFileMode(p.Config, UnixFileMode.UserRead | UnixFileMode.UserExecute); bool shut; try { File.WriteAllText(p.At("try"), ""); File.Delete(p.At("try")); shut = false; } catch (UnauthorizedAccessException) { shut = true; }
            if (shut) { took = Quickest("windowed"); Check(took < 90 && p["window"] == "fullscreen", "a read-only folder: the same", took + " ms, " + p["window"]); } else Console.WriteLine("(a read-only folder: not tried, this user may write there all the same)");
            File.SetUnixFileMode(p.Config, mode); return;
        }
        File.SetAttributes(SavedFile.At(p.Root), FileAttributes.ReadOnly); p.S.ChangeSetting("window", "windowed"); Check(p.Prompt == "asked" && p["window"] == "fullscreen", "a read-only file: said, and the row goes back"); p.S.Activate("modal:yes"); File.SetAttributes(SavedFile.At(p.Root), FileAttributes.Normal);
    }

    // The game's Esc menu or an editor writes the files while a row is open here, or an older file is put back.
    static void ChangedOutside(string temporary)
    {
        using var p = new Place(temporary, "outside", ("display", "window = windowed\nvolume = 50\n"));
        p.Tab("Display & Graphics"); p.OpenRow("pacing"); Check((string?)p.Get("_openDropdownKey") == "pacing", "a list is open");
        p.OutsideDisplay("window = fullscreen\nvolume = 30\n"); p.S.ReloadSettingsIfChanged(); p.Press(PhysicalKey.Escape);
        Check(p["window"] == "fullscreen" && p["volume"] == "30", "changed outside while a list was open: shown once it is closed", p["window"] + ", " + p["volume"]);
        p.OutsideDisplay("window = borderless\nvolume = 20\n"); p.S.ChangeSetting("overlay", "0");
        Check(p.Display == "window = borderless\noverlay = 0\nvolume = 20\n" && p["window"] == "borderless" && p["volume"] == "20", "changed outside just before a change here: both are in the file, and shown", p.Display + p["window"] + ", " + p["volume"]);
        // a text box left as it was does not write its old text over the new one
        p.Outside("online.name", "Before"); p.S.ReloadSettingsIfChanged(); p.Tab("Online"); p.OpenRow("name"); Check(p.Box.Text == "Before", "a name's box is open", p.Box.Text ?? "");
        p.Outside("online.name", "After"); p.S.ReloadSettingsIfChanged(); p.S.Focus(); p.Frame(); Check(p.Saved("online.name") == "After" && p["name"] == "After", "a text box left unchanged keeps the name that was written outside meanwhile", p.Saved("online.name") + p["name"]);
        // its row gone from under it
        p.Outside("online.server", "lobby.example:39421 abc"); p.S.ReloadSettingsIfChanged(); p.Tab("Online"); p.OpenRow("server"); bool open = (string?)p.Get("_editingKey") == "server"; p.Box.Text = "other.example:1";
        p.Outside("online.server", "auto"); p.S.ReloadSettingsIfChanged(); p.Frame(); p.S.Focus(); p.Frame();
        Check(open && p["lobby"] == "auto" && p.Saved("online.server") == "auto" && !p.Box.IsVisible, "a server being typed, and the official servers chosen in the game: the box closes with its row", $"{open} {p["lobby"]} {p.Saved("online.server")} {p.Box.IsVisible}");
        // an older copy of the file put back, or the file deleted
        SavedFile.SetDisplay(p.Root, "window = windowed\n"); File.SetLastWriteTimeUtc(SavedFile.At(p.Root), new DateTime(2020, 1, 1, 0, 0, 0, DateTimeKind.Utc)); p.S.ReloadSettingsIfChanged(); Check(p["window"] == "windowed", "an older settings.ini put back is seen", p["window"]);
        p.OutsideDisplay("window = borderless\n"); p.S.ReloadSettingsIfChanged(); File.Delete(SavedFile.At(p.Root)); p.S.ReloadSettingsIfChanged(); Check(p["window"] == "windowed", "settings.ini deleted is seen", p["window"]);
    }

    // B or Esc puts back the old value, in a list, a text box, a level and choices beside each other, also when the file changed meanwhile.
    static void PutBack(string temporary)
    {
        using var p = new Place(temporary, "back", ("display", "window = windowed\nvolume = 50\n"), ("online.name", "Before"));
        void To(string tab, string key) { p.Tab(tab); p.S.Focus(); if ((bool)p.Get("_sideColumn")) p.Press(PhysicalKey.Enter); var vis = ((Array)p.Call("GetVisibleSettings")!).Cast<object>().ToList(); typeof(ClassicSurface).GetField("_sel", Any)!.SetValue(p.S, vis.IndexOf(p.Row(key))); p.Frame(); p.Press(PhysicalKey.Enter); }
        To("Online", "name"); Check((string?)p.Get("_editingKey") == "name", "Enter opens the name's box"); p.Box.Text = "Typed"; p.Press(PhysicalKey.Escape);
        Check(p["name"] == "Before" && p.Saved("online.name") == "Before" && p.Get("_editingKey") == null, "Esc in a text box puts back the old text", p["name"] + " " + p.Saved("online.name"));
        To("Online", "name"); p.Box.Text = "Typed"; p.Outside("online.name", "Outside"); p.S.ReloadSettingsIfChanged(); p.Press(PhysicalKey.Escape); Check(p["name"] == "Outside" && p.Saved("online.name") == "Outside", "Esc in a text box, the file changed meanwhile: the file's", p["name"]);
        To("Online", "name"); p.Box.Text = "Typed"; p.Press(PhysicalKey.Enter); Check(p["name"] == "Typed" && p.Saved("online.name") == "Typed", "Enter keeps the text");
        To("Online", "name"); p.Box.Text = "Clicked away"; p.Tab("Game"); Check(p["name"] == "Clicked away", "so does a click elsewhere", p["name"]);
        To("Game", "volume"); Check((string?)p.Get("_editRow") == "volume", "Volume is held"); p.Press(PhysicalKey.ArrowLeft); p.OutsideDisplay("window = windowed\nvolume = 70\n"); p.S.ReloadSettingsIfChanged(); p.Press(PhysicalKey.Escape); Check(p["volume"] == "70" && p.Display.Contains("volume = 70"), "Esc on Volume, the file changed meanwhile: the file's", p["volume"]);
        To("Display & Graphics", "window"); p.Press(PhysicalKey.ArrowRight); p.Press(PhysicalKey.Escape); Check(p["window"] == "windowed", "Esc on choices beside each other puts back the old one");
        To("Display & Graphics", "aspect"); p.Press(PhysicalKey.ArrowDown); p.Press(PhysicalKey.Escape); Check(p["aspect"] == "16:9" && !p.Display.Contains("aspect"), "Esc in a list puts back the old one, and writes nothing");
        // a text box opened and left while the game runs has nothing to say
        To("Online", "name"); p.S.GameRunning = true; p.Press(PhysicalKey.Escape); Check(p.Prompt == "", "a text box left unchanged while the game runs says nothing"); if (p.Prompt != "") p.S.Activate("modal:yes"); p.S.GameRunning = false;
    }

    static void NoFolder(string temporary)
    {
        using var p = new Place(temporary, "nofolder"); Directory.Delete(p.Config, true);
        p.S.ChangeSetting("region", "sa"); p.S.ChangeSetting("complete_save", "off"); p.S.ChangeSetting("reports", "off"); p.S.ChangeSetting("volume", "30"); p.S.ChangeSetting("name", "Synthetic"); p.S.ChangeSetting("lobby", "lan");
        Check(p.Prompt == "", "the config folder deleted while the launcher is open: changes are saved, nothing is said"); if (p.Prompt != "") p.S.Activate("modal:yes");
        p.Open(); Check(p["region"] == "sa" || p["lobby"] == "lan", "and are there after a restart"); Check(p["complete_save"] == "off" && p["reports"] == "off" && p["volume"] == "30" && p["name"] == "Synthetic" && p["lobby"] == "lan", "each of them", string.Join(", ", new[] { "complete_save", "reports", "volume", "name", "lobby" }.Select(k => p[k])));
    }

    // Every choice of every row: chosen, and there again when the files are read anew.
    static void RoundTrip(string temporary)
    {
        using var p = new Place(temporary, "round"); int tried = 0; var lost = new List<string>(); bool sounds = p.S.SoundsOn;
        foreach (string key in SettingCatalog.For(SettingLaunchers.Avalonia).Where(s => s.Kind is SettingKind.Choice or SettingKind.Slider && !s.Key.StartsWith("room_")).Select(s => s.Key))
            foreach (string value in key == "volume" ? ["0", "35", "100"] : p.Values(key).Where(v => (key, v) != ("renderer", "direct3d11") || ClassicSurface.RowsOf != DesktopPlatform.MacOS))   // (no Renderer row on a Mac: that value shows as auto)
            {
                if (value is "yuzu") continue;   // (Windows only: RoomsChecks.cs)
                if (key == "direct") p.S.ChangeSetting("lobby", "lan"); else if (key is "region" or "rooms_relay") p.S.ChangeSetting("lobby", "auto");
                p.S.ChangeSetting(key, value); if (key == "lobby" && value == "private") p.S.ChangeSetting("code", "abc"); if (key == "lobby" && value == "custom") p.S.ChangeSetting("server", "10.0.0.2:39420");
                p.S.Navigate("play"); p.S.Navigate("settings"); tried++;
                if (p[key] != value) lost.Add($"{key} {value} is {p[key]}");
            }
        p.S.SoundsOn = sounds; UiLocale.Select("en");
        Check(lost.Count == 0 && tried > 90, $"every choice of every row is there when the files are read again ({tried} tried)", string.Join(", ", lost));
    }
}
