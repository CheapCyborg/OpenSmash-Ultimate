using System;
using System.Collections.Generic;
using System.Linq;

namespace OpenSmash.Launcher
{
    // Every setting of the game's that the launcher's Settings page shows: its name in config/settings.ini (OpenSmash.Core/SavedSettings.cs,
    // whose defaults are the game's own table's). The launcher shows a missing value as that default and writes only what the
    // player changes, so a fresh download shows what the game will do and writes nothing.
    // tests/test_launcher_defaults.py checks the lists below against the game's (engine/ui/gpu_menu.c, engine/core/language.h ...).
    static class SettingDefaults
    {
        public static readonly Dictionary<string, string> Saved = new()
        {
            ["ui_language"] = "general.menu_language", ["language"] = "general.language", ["show_advanced"] = "general.show_advanced",
            ["window"] = "display.window", ["width"] = "display.width", ["height"] = "display.height", ["pacing"] = "display.pacing",
            ["render_scale"] = "display.render_scale", ["gpu"] = "display.gpu", ["renderer"] = "display.renderer", ["aspect"] = "display.aspect",
            ["hide_cursor"] = "display.hide_cursor", ["overlay"] = "display.overlay", ["net_ping"] = "display.net_ping", ["volume"] = "audio.volume",
            ["direct"] = "online.direct", ["rooms_relay"] = "online.rooms_relay", ["name"] = "online.name", ["region"] = "online.region",
            ["online_delay"] = "online.delay", ["max_ping"] = "online.max_ping",
        };

        // (controllers.ini's [general]: engine/input/hle_pad.c)
        static readonly Dictionary<string, string> Pads = new() { ["keyboard_player"] = "1", ["background"] = "1" };

        public static string Of(string key) => Pads.TryGetValue(key, out string? value) ? value : OpenSmash.Core.SavedSettings.Default(Saved[key]);

        /// <summary>what is saved, else the game's default</summary>
        public static string Value(string root, string key) => OpenSmash.Core.SavedSettings.Get(root, Saved[key]) ?? Of(key);

        public static void Set(string root, string key, string? value) => OpenSmash.Core.SavedSettings.Set(root, Saved[key], value);

        // The values each list offers, as the game's settings menu (Esc) cycles through them.
        public static readonly Dictionary<string, string[]> Choices = new()
        {
            ["window"] = new[] { "windowed", "borderless", "fullscreen" },
            ["window_size"] = new[] { "1280x720", "1600x900", "1920x1080", "2560x1440", "3840x2160" },
            ["pacing"] = new[] { "clock", "vrr", "display" },
            ["render_scale"] = new[] { "1", "auto", "1.5", "2", "3" },
            ["renderer"] = new[] { "auto", "direct3d11", "vulkan" },
            ["lobby"] = new[] { "auto", "private", "custom", "host", "lan", "offline" },   // (an older "eos" - Epic Online Services, gone in 0.5.0 - reads as "auto": LineFromLobby)
            // (our regions only: Europe, North America East, South America. "auto" - the game's default, the closest - is shown as the region
            // it plays on and written only when the player picks one: OpenSmash.Core.OnlineSettings.RegionShown)
            ["region"] = OpenSmash.Core.ServerRegion.All.Select(r => r.Id).ToArray(),
            ["aspect"] = new[] { "16:9", "auto", "21:9", "32:9" },   // (gpu_menu.c R_ASPECT's SHAPES)
            // (engine/core/language.h LANGUAGE_CODES, after "auto")
            ["language"] = new[] { "auto", "ja", "en-US", "en-GB", "fr", "fr-CA", "de", "it", "es", "es-419", "zh-Hans", "zh-Hant", "ko", "nl", "ru" },
            ["online_delay"] = new[] { "auto" }.Concat(Enumerable.Range(0, OnlineDelayMax + 1).Select(d => d.ToString())).ToArray(),
            ["max_ping"] = new[] { "off" }.Concat(Enumerable.Range(1, MaxPingTop / MaxPingStep).Select(k => (k * MaxPingStep).ToString())).ToArray(),
            ["show_advanced"] = new[] { "0", "1" },
        };

        // The most frames the in-game menu offers for the online input delay (gpu_menu.c R_NET_DELAY, hle_online_delay.c DELAY_MAX).
        public const int OnlineDelayMax = 25;

        // The in-game menu's "Max ping" (engine/core/net_maxping.h MAX_PING_STEP, MAX_PING_TOP): off, or a multiple of 25 up to 200.
        public const int MaxPingStep = 25, MaxPingTop = 200;

        public static readonly string[] MaxPingLabels =
            new[] { "Off" }.Concat(Enumerable.Range(1, MaxPingTop / MaxPingStep).Select(k => k * MaxPingStep + " ms")).ToArray();

        // The saved max_ping as net_maxping.h's max_ping_parse reads it: the nearest multiple of 25, 200 at most; no number is off.
        public static string MaxPing(string? line)
        {
            line = (line ?? "").Trim();
            int n = 0, i = 0;
            while (i < line.Length && char.IsAsciiDigit(line[i]) && n < 100000) n = n * 10 + (line[i++] - '0');
            n = Math.Min((n + MaxPingStep / 2) / MaxPingStep * MaxPingStep, MaxPingTop);
            return n == 0 ? "off" : n.ToString();
        }

        public static readonly string[] LanguageLabels =
        {
            "System language", "Japanese", "English (US)", "English (UK)", "French", "French (Canada)", "German", "Italian",
            "Spanish (Spain)", "Spanish (Latin America)", "Chinese (Simplified)", "Chinese (Traditional)", "Korean", "Dutch", "Russian",
        };

        public static readonly string[] OnlineDelayLabels =
            new[] { "Auto" }.Concat(Enumerable.Range(0, OnlineDelayMax + 1).Select(d => d == 1 ? "1 frame" : d + " frames")).ToArray();

        // The rows behind "Show advanced settings", as the in-game Display page hides them (gpu_menu.c's "rare" rows that the
        // launchers have: Graphics card, Show FPS, Hide mouse cursor).
        public static readonly string[] AdvancedKeys = { "gpu", "overlay", "hide_cursor" };

        // The saved language as the game reads it (engine/core/language.h language_pick, simplified): a code the list has,
        // any case; "auto" or nothing is auto; anything else is kept as typed (shown as it is, written back only if changed).
        public static string Language(string? v)
        {
            v = (v ?? "").Trim();
            if (v == "") return "auto";
            foreach (var code in Choices["language"])
                if (code.Equals(v, StringComparison.OrdinalIgnoreCase)) return code;
            return v;
        }

        // The saved online delay as hle_online_delay.c reads it: a number (0 to 25, larger is 25), else auto.
        public static string OnlineDelay(string? line)
        {
            line = (line ?? "").Trim();
            if (line.Length == 0 || line[0] < '0' || line[0] > '9') return "auto";
            int n = 0, i = 0;
            while (i < line.Length && char.IsAsciiDigit(line[i]) && n <= OnlineDelayMax) n = n * 10 + (line[i++] - '0');
            return Math.Min(n, OnlineDelayMax).ToString();
        }

        // The server regions as the list shows them (OpenSmash.Core.ServerRegion: engine/net/net.h's NET_REGION_TABLE).
        public static readonly string[] RegionLabels = OpenSmash.Core.ServerRegion.All.Select(r => r.Id switch { "eu" => "Europe", "na-east" => "North America East", "sa" => "South America", _ => r.Label }).ToArray();

        // The region row's value: an install's own official server when it names one; null: the list's own label (the row
        // holds a region's id: OpenSmash.Core.OnlineSettings.RegionShown).
        public static string? RegionShown(string? repo, string value) =>
            OpenSmash.Core.OfficialLobby.Override(repo) is { } other ? other : null;

        // The official lobby's DNS name (OpenSmash.Core.OfficialLobby, engine/net/net.h's NET_OFFICIAL_LOBBY). The older public
        // lobbies are replaced by it: their lines mean it (OfficialLobby.Means, as engine/net/net_relay.c reads them).
        public const string PublicLobby = OpenSmash.Core.OfficialLobby.Default;

        // The saved server read as the game's settings menu reads it (engine/ui/gpu_menu.c net_load):
        // the lobby choice, the lobby code and a server of your own. An "eos" line (Epic Online Services, gone in 0.5.0)
        // is the official lobby (OfficialLobby.Means).
        public static (string Lobby, string Code, string Server) LobbyFromLine(string line)
        {
            var words = (line ?? "").Split(new[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries);
            string host = words.Length > 0 ? words[0] : "", code = words.Length > 1 ? words[1] : "";
            if (host == "" || host.Equals("off", StringComparison.OrdinalIgnoreCase)) return ("offline", code, "");
            if (host.Equals("lan", StringComparison.OrdinalIgnoreCase)) return ("lan", code, "");
            if (host.Equals("host", StringComparison.OrdinalIgnoreCase)) return ("host", code, "");
            if (OpenSmash.Core.OfficialLobby.Means(host))
                return (code == "" ? "auto" : "private", code, "");
            return ("custom", code, host);
        }

        // A server address that is the official lobby (a region's, or an older public lobby's - replaced - with or without
        // the port): "Your own server" with it is the Public lobby (issue #389: an older launcher.ini's custom server
        // smash.recomps.wtf:39421 was written back at Play).
        public static bool MeansPublicLobby(string? host)
        {
            host = (host ?? "").Trim();
            return host != "" && (IsOldLobby(host) || OpenSmash.Core.ServerRegion.OfLobby(host) != null);
        }

        static bool IsOldLobby(string host) => OpenSmash.Core.OfficialLobby.Older.Any(o => host.StartsWith(o, StringComparison.OrdinalIgnoreCase));

        // The saved server names a public lobby the official one replaced (smash.recomps.wtf, opensmash-lobby.duckdns.org): to
        // be written again as what it means, "auto" or the official lobby with its code.
        public static bool IsOldLobbyLine(string? line)
        {
            var words = (line ?? "").Split(new[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries);
            return words.Length > 0 && IsOldLobby(words[0]);
        }

        // The line the game's settings menu writes for a choice (engine/ui/gpu_menu.c net_save_server).
        public static string LineFromLobby(string lobby, string code, string server)
        {
            code = (code ?? "").Replace(" ", "");
            server = (server ?? "").Trim();
            if (lobby == "custom" && MeansPublicLobby(server)) lobby = code == "" ? "auto" : "private";
            return lobby switch
            {
                "offline" => "off",
                "lan" => "lan",
                "host" => code == "" ? "host" : "host " + code,
                "private" => PublicLobby + " " + (code == "" ? "friends" : code),
                "custom" => (server == "" ? "127.0.0.1:39420" : server) + (code == "" ? "" : " " + code),
                _ => "auto",   // (the official lobby, the server region's: engine/net/net_relay.c, net_region.c)
            };
        }

        // The renderer as the launcher shows it (engine/gfx/common/renderer.h's renderer_parse on Windows).
        public static string Renderer(string? v) => (v ?? "").Trim().ToLowerInvariant() switch
        {
            "vulkan" or "vk" => "vulkan",
            "direct3d11" or "direct3d" or "dx11" => "direct3d11",
            _ => "auto",
        };
    }
}
