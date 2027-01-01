// SPDX-License-Identifier: GPL-3.0-or-later
// config/settings.ini on this side of it (OpenSmash.Core SavedSettings.cs), on made-up installs: what an install had before it is
// carried over as the game does (engine/core/saved.c; tests/test_config_folder.py holds the game's half, and has the two on one folder).
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using OpenSmash.Core;

static class SavedSettingsChecks
{
    /// <summary>saved &lt;install&gt; [&lt;name&gt; &lt;value&gt;]: a setting changed, then all that is set (tests/test_config_folder.py)</summary>
    public static void Print(string[] args)
    {
        if (args.Length == 4) SavedSettings.Set(args[1], args[2], args[3] == "-" ? null : args[3]);
        Console.OutputEncoding = new System.Text.UTF8Encoding(false);
        foreach (string name in SavedSettings.Names)
            if (SavedSettings.Get(args[1], name) is { } value) Console.WriteLine(name + "=" + value);
    }

    public static void Run(Action<bool, string> check)
    {
        string top = Path.Combine(Path.GetTempPath(), "os-saved-" + Guid.NewGuid().ToString("N"));
        int n = 0;
        string Install(params (string File, string Text)[] files)
        {
            string root = Path.Combine(top, "i" + n++);
            Directory.CreateDirectory(root);
            foreach (var (file, text) in files) { string f = Path.Combine(root, file); Directory.CreateDirectory(Path.GetDirectoryName(f)); File.WriteAllText(f, text); }
            return root;
        }
        string Ini(string root) => File.ReadAllText(Path.Combine(root, "config", "settings.ini")).Replace("\r\n", "\n");
        try
        {
            string root = Install();
            check(SavedSettings.Names.All(s => SavedSettings.Get(root, s) == null) && SavedSettings.Default("display.window") == "windowed" && !Directory.Exists(Path.Combine(root, "config")),
                  "settings: nothing set in a new install, and reading makes no file");
            SavedSettings.Set(root, "online.name", "  Bob #1 ; the \"best\"  ");
            check(SavedSettings.Get(root, "online.name") == "Bob #1 ; the \"best\"" && Ini(root).EndsWith("\n[online]\nname = Bob #1 ; the \"best\"\n"), "settings: a name keeps its # and ;");
            SavedSettings.Set(root, "online.name", "");
            check(SavedSettings.Get(root, "online.name") == null && !Ini(root).Contains("name ="), "settings: an empty value is not set");

            root = Install(("config/settings.ini", "; mine\n[display]\n; why\nwindow = windowed\nfuture = 1\n\n[online]\nname = A\n"));
            SavedSettings.Set(root, "display.window", "fullscreen"); SavedSettings.Set(root, "display.gpu", "radeon");
            check(Ini(root) == "; mine\n[display]\n; why\nwindow = fullscreen\nfuture = 1\ngpu = radeon\n\n[online]\nname = A\n", "settings: the other lines stay, comments and unknown keys too");

            // an install from before settings.ini, started since the config folder: read where it is, carried over at the first change
            root = Install(("config/version.ini", "version = 1\n"), ("config/display.ini", "; old\nwidth = 800\nwindow = borderless   ; mine\nwidth = 900\nrunahead = 2\nui_language = de\n"),
                           ("config/online_name.txt", "# your name\nBob #1\n"), ("config/server_region.txt", "sa\n"), ("config/launcher.ini", "[opensmash]\nhot_reload_mod_assets = 1\ncode = x\n"),
                           ("online_server.txt", "# the lobby\nauto\n"), ("config/controllers.ini", "[general]\nrumble = 0\n"));
            check(SavedSettings.Get(root, "display.window") == "borderless" && SavedSettings.Get(root, "display.width") == "900" && SavedSettings.Get(root, "online.name") == "Bob #1"
                  && !File.Exists(Path.Combine(root, "config", "settings.ini")), "settings: an older install's files are read");
            SavedSettings.Set(root, "audio.volume", "40");
            check(Ini(root).Contains("\n[general]\nmenu_language = de\n\n[display]\nwindow = borderless\nwidth = 900\n") && Ini(root).Contains("\n[online]\nname = Bob #1\nregion = sa\n")
                  && Ini(root).Contains("hot_reload_assets = 1\n") && Ini(root).EndsWith("\n[audio]\nvolume = 40\n") && !Ini(root).Contains("runahead") && !Ini(root).Contains("server ="),
                  "settings: carried over at the first change: " + Ini(root));
            check(Directory.GetFiles(Path.Combine(root, "config")).Select(Path.GetFileName).OrderBy(f => f, StringComparer.Ordinal).SequenceEqual(new[] { "controllers.ini", "launcher.ini", "settings.ini", "version.ini" })
                  && Directory.GetFiles(Path.Combine(root, "config", "old")).Length == 3 && File.ReadAllText(Path.Combine(root, "config", "old", "online_name.txt")) == "# your name\nBob #1\n",
                  "settings: the old files are kept in config/old");
            check(SavedSettings.Get(root, "online.server") == "auto", "settings: the download's own server while none is set");
            File.WriteAllText(Path.Combine(root, "online_server.txt"), "other.example:1\n");
            check(SavedSettings.Get(root, "online.server") == "other.example:1", "settings: and as an update changes it");
            SavedSettings.Set(root, "online.server", "off");
            check(SavedSettings.Get(root, "online.server") == "off", "settings: one that is set wins over it");

            root = Install(("display.ini", "window = borderless\n"), ("online_direct.txt", "off\n"));   // (from before the config folder)
            SavedSettings.Set(root, "display.window", "fullscreen");
            check(SavedSettings.Get(root, "display.window") == "fullscreen" && SavedSettings.Get(root, "online.direct") == "off" && File.ReadAllText(Path.Combine(root, "display.ini")) == "window = borderless\n",
                  "settings: from the install's folder too, whose files stay");
            foreach (var (text, want) in new[] { ("renderer = d3d11\n", "d3d11"), ("renderer = d3d11\nrenderer_menu = direct3d11\n", "direct3d11"), ("renderer_menu = vulkan\nrenderer = D3D11\n", "vulkan"),
                                                 ("renderer = auto\nrenderer_menu = direct3d11\n", "auto"), ("renderer = vulkan\nrenderer_menu = direct3d11\n", "vulkan"), ("renderer_menu = vulkan\n", null) })
                check(SavedSettings.Get(Install(("display.ini", text)), "display.renderer") == want, "settings: #429, " + text.Trim().Replace("\n", ", ") + ": " + want);

            // the game could not make config/ and wrote beside it
            root = Install(("settings.ini", "[audio]\nvolume = 7\n"));
            SavedSettings.Set(root, "audio.volume", "8");
            check(SavedSettings.Get(root, "audio.volume") == "8" && !Directory.Exists(Path.Combine(root, "config")), "settings: beside config/ as the game left it");

            // what cannot be written is said, and the old files stay in use
            root = Install(("display.ini", "window = borderless\n"), ("config", "a file where the folder would go\n"));
            bool said = false;
            try { SavedSettings.Set(root, "display.window", "fullscreen"); } catch (Exception e) when (e is IOException || e is UnauthorizedAccessException) { said = true; }
            check(said && SavedSettings.Get(root, "display.window") == "borderless", "settings: a save that fails says so, and the old file is still read");
        }
        finally { try { Directory.Delete(top, true); } catch { } }
    }
}
