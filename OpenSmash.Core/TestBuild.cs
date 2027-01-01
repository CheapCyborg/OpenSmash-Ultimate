// SPDX-License-Identifier: GPL-3.0-or-later
// A test build: a package made by hand for a few people to try (tools/release/make_test_build.py), known by its file
// tools/test_build.txt. It plays between friends (PLAY > Host / Join) and with nobody else: the official lobbies, the accounts,
// ranked play, reports, updates and news lead nowhere, and what the launcher notes for this Windows user stays in the package's own folder, so
// that an OpenSmash already on the PC opens as before. The installer goes by the same file (tools/install_opensmash.ps1).
using System;
using System.Collections.Generic;
using System.IO;

namespace OpenSmash.Core
{
    public static class TestBuild
    {
        const string Nowhere = "127.0.0.1:9";

        /// <summary>whether this program runs in one (Begin): Ranked, which is SSBU Arena's own ladder, is not offered there</summary>
        public static bool On { get; private set; }

        public static string Marker(string root) => Path.Combine(root, "tools", "test_build.txt");
        public static bool Is(string root) => !string.IsNullOrEmpty(root) && File.Exists(Marker(root));

        /// <summary>what this program, the setup and the game are told in a test build's folder</summary>
        public static Dictionary<string, string> Environment(string root) => new()
        {
            ["OPENSMASH_UPDATE"] = "off",
            ["OPENSMASH_FORCED_UPDATE"] = "0",
            ["OPENSMASH_STALE_CHECK"] = "0",
            ["OPENSMASH_SETUP_REPORTS"] = "0",
            ["OPENSMASH_BETA_DATA"] = "0",
            ["OPENSMASH_SUPABASE_URL"] = "http://" + Nowhere,
            ["OPENSMASH_SUPABASE_KEY"] = "none",
            ["OPENSMASH_GITHUB_API"] = "http://" + Nowhere,
            ["OPENSMASH_GITHUB_WEB"] = "http://" + Nowhere,
            ["OPENSMASH_ARENA_API"] = "http://" + Nowhere,
            ["OPENSMASH_ARENA_WEB"] = "http://" + Nowhere,
            ["OPENSMASH_ONLINE_COUNT"] = "lobby",
            ["OPENSMASH_NOTICES_URL"] = "http://" + Nowhere + "/notices.json",
            ["OPENSMASH_SETTINGS_DIR"] = Path.Combine(root, "app-data"),
            ["OPENSMASH_ARENA_INSTALL_PATH_FILE"] = Path.Combine(root, "app-data", "no-arena.txt"),
            ["SSBU_OFFICIAL_LOBBY"] = Nowhere,
            ["SSBU_NEWS"] = "0",
            ["SSBU_DISCORD"] = "0",
            ["SSBU_BETA_DATA"] = "0",
        };

        /// <summary>first thing at a start: whether root is a test build's folder; then this process is told, and through it all it starts</summary>
        public static bool Begin(string root)
        {
            On = Is(root);
            if (!On) return false;
            foreach (var entry in Environment(root)) System.Environment.SetEnvironmentVariable(entry.Key, entry.Value);
            return true;
        }
    }
}
