// config/settings.ini in the tests' words: [general], [display] and [audio] as one run of "key = value" lines, each in the section it
// belongs to, and one setting of any section by its name (OpenSmash.Core SavedSettings.cs). Lines are kept as written: odd ones are the point.
using System.Text;
using OpenSmash.Core;
static class SavedFile
{
    public static string At(string root) => Path.Combine(root, "config", SavedSettings.FileName);
    static bool Shown(string section) => section is "general" or "display" or "audio";

    static IEnumerable<(string Section, string Line)> Lines(string root)
    {
        string section = "";
        if (!File.Exists(At(root))) yield break;
        foreach (string line in File.ReadAllText(At(root)).Replace("\r\n", "\n").Split('\n'))
            if (line.StartsWith('[')) section = line.Trim('[', ']'); else if (line.Trim() != "" && section != "") yield return (section, line);
    }

    public static string Display(string root) => string.Concat(Lines(root).Where(l => Shown(l.Section)).Select(l => l.Line + "\n"));

    /// <summary>as the game's menu or an editor writes them: all of these lines anew, the other sections as they are</summary>
    public static void SetDisplay(string root, string text)
    {
        string SectionOf(string line) => SavedSettings.Names.FirstOrDefault(n => Shown(n.Split('.')[0]) && n.Split('.')[1].Equals(line.Split('=')[0].Trim(), StringComparison.OrdinalIgnoreCase))?.Split('.')[0] ?? "display";
        var lines = text.Replace("\r\n", "\n").Split('\n').Where(l => l.Trim() != "").Select(l => (Section: SectionOf(l), Line: l)).Concat(Lines(root).Where(l => !Shown(l.Section)));
        var file = new StringBuilder();
        foreach (var section in lines.GroupBy(l => l.Section).OrderBy(g => Array.IndexOf(["general", "display", "audio"], g.Key) is var at and >= 0 ? at : 9)) file.Append($"[{section.Key}]\n" + string.Concat(section.Select(l => l.Line + "\n")));
        Directory.CreateDirectory(Path.GetDirectoryName(At(root))!); File.WriteAllText(At(root), file.ToString());
    }
}
