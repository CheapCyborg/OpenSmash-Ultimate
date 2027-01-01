// SPDX-License-Identifier: GPL-3.0-or-later
// What the player set: config/settings.ini, which the game's menu (Esc) writes too. The same rules as engine/core/saved.h and saved.c:
// the file holds only what was set (null here: the game's default), a comment has a line of its own, and what the files of before it
// say (display.ini, online_*.txt, ...) is carried over once, at the first change here or at the game's first start, whichever is first.
// Those files then go to config/old. A setting's name is "section.key"; the names and defaults are engine/include/engine/settings.inc's,
// which writes SavedSettings.generated.cs (python tools/repo/settings.py --write).
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;

namespace OpenSmash.Core
{
    public static partial class SavedSettings
    {
        public const string FileName = "settings.ini";
        // (in the install's own folder: the lobby a download comes with, which an update may change. Read while settings.ini names none.)
        const string ShippedServer = "online_server.txt";

        sealed record Row(string Name, string File, string Old, string Default)
        {
            public string Section => Name.Substring(0, Name.IndexOf('.'));
            public string Key => Name.Substring(Name.IndexOf('.') + 1);
        }

        public static IEnumerable<string> Names => Rows.Select(r => r.Name);

        static Row Of(string name) => Rows.FirstOrDefault(r => r.Name == name) ?? throw new KeyNotFoundException(name);

        /// <summary>the game's own value when nothing is set ("": none of its own)</summary>
        public static string Default(string name) => Of(name).Default;

        /// <summary>config/settings.ini; the game writes it beside config/ while that folder cannot be made (engine/core/hle_config.c)</summary>
        public static string PathOf(string root)
        {
            string own = Path.Combine(root, "config", FileName), beside = Path.Combine(root, FileName);
            return !File.Exists(own) && File.Exists(beside) && !File.Exists(Path.Combine(root, "config", "version.ini")) ? beside : own;
        }

        /// <summary>the files whose dates say that a setting changed</summary>
        public static IEnumerable<string> Files(string root) =>
            new[] { PathOf(root), Path.Combine(root, ShippedServer) }.Concat(Rows.Select(r => OldFile(root, r, false)).Where(f => f != null)).Distinct();

        /// <summary>null when it is not set</summary>
        public static string Get(string root, string name)
        {
            var row = Of(name);
            string path = PathOf(root), value = File.Exists(path) ? IniFile.Value(path, row.Section, row.Key, whole: true) : OldValue(root, row, false);
            if (value == null && row.File == ShippedServer && IniFile.FirstLine(Path.Combine(root, ShippedServer)) is { Length: > 0 } shipped) return shipped;
            return value;
        }

        /// <summary>null or "": not set any more</summary>
        public static void Set(string root, string name, string value)
        {
            var row = Of(name);
            string path = PathOf(root);
            if (!File.Exists(path)) CarryOver(root, path);
            value = value?.Replace('\r', ' ').Replace('\n', ' ').Trim();
            IniFile.Set(path, row.Section, row.Key, value == "" ? null : value, whole: true);
        }

        static string OldFile(string root, Row row, bool inConfig)
        {
            string file = Path.Combine(root, "config", row.File);
            if (File.Exists(file)) return file;
            // (config/ made: what is beside it does not count)
            return inConfig || row.File == ShippedServer || File.Exists(Path.Combine(root, "config", "version.ini")) || !File.Exists(file = Path.Combine(root, row.File)) ? null : file;
        }

        static string OldValue(string root, Row row, bool inConfig)
        {
            string file = OldFile(root, row, inConfig);
            if (file == null) return null;
            if (row.Old == "") return IniFile.FirstLine(file) is { Length: > 0 } line ? line : null;
            if (row.File != "display.ini") return IniFile.Value(file, "opensmash", row.Old);
            string value = IniFile.Value(file, null, row.Old, last: true);
            // (#429: a launcher of the v0.3.0 alphas wrote renderer = d3d11 at every Play; renderer_menu was the menu's own choice then)
            return row.Old == "renderer" && string.Equals(value, "d3d11", StringComparison.OrdinalIgnoreCase)
                && IniFile.Value(file, null, "renderer_menu", last: true) is { Length: > 0 } chosen ? chosen : value;
        }

        static void CarryOver(string root, string path)
        {
            var text = new StringBuilder(string.Join(Environment.NewLine, Head) + Environment.NewLine);
            string section = "";
            foreach (var row in Rows)
            {
                if (OldValue(root, row, false) is not { Length: > 0 } value) continue;
                if (row.File == "display.ini" && string.Equals(value, row.Default, StringComparison.OrdinalIgnoreCase)) continue;   // (the game wrote that file with every default in it)
                if (row.Section != section) text.Append(Environment.NewLine + "[" + (section = row.Section) + "]" + Environment.NewLine);
                text.Append(row.Key + " = " + value + Environment.NewLine);
            }
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            string part = path + ".tmp";
            try { File.WriteAllText(part, text.ToString(), new UTF8Encoding(false)); File.Move(part, path); }
            finally { try { File.Delete(part); } catch (Exception e) when (e is IOException || e is UnauthorizedAccessException) { } }
            foreach (string name in Rows.Select(r => r.File).Distinct().Where(f => f != "launcher.ini"))   // (the launcher's own: it stays)
                try
                {
                    string from = Path.Combine(root, "config", name), old = Path.Combine(root, "config", "old");
                    if (!File.Exists(from)) continue;
                    Directory.CreateDirectory(old);
                    File.Move(from, Path.Combine(old, name), true);
                }
                catch (Exception e) when (e is IOException || e is UnauthorizedAccessException) { }   // (not read any more: the game moves it at its next start)
        }
    }
}
