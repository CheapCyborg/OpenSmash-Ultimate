// A test build's folder (OpenSmash.Core TestBuild.cs): known by its marker, and then nothing outside is asked.
using System;
using System.IO;
using System.Linq;
using OpenSmash.Core;

static class TestBuildChecks
{
    public static void Run(Action<bool, string> check)
    {
        string root = Path.Combine(Path.GetTempPath(), "opensmash-test-build-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(Path.Combine(root, "tools"));
        var names = TestBuild.Environment(root).Keys.ToArray();
        var before = names.Select(Environment.GetEnvironmentVariable).ToArray();
        try
        {
            check(!TestBuild.Begin(root) && names.Zip(before).All(x => Environment.GetEnvironmentVariable(x.First) == x.Second), "an ordinary folder: nothing is set");
            check(!Updater.DevCopy(root), "an ordinary folder follows its updates");
            File.WriteAllText(TestBuild.Marker(root), "test\n");
            check(TestBuild.Begin(root), "the marker makes it a test build");
            check(Updater.Off && Updater.DevCopy(root), "a test build does not update itself");
            check(OfficialLobby.All(root).SequenceEqual(new[] { "127.0.0.1:9" }), "no official lobby is asked");
            check(AccountService.Load(root).Url.StartsWith("http://127.0.0.1:", StringComparison.Ordinal), "no accounts service is asked");
            check(Notices.Source.StartsWith("http://127.0.0.1:", StringComparison.Ordinal), "no news is asked for");
            check(TestBuild.On, "Ranked is not offered (the launcher's ArenaSupported)");
            check(new[] { "OPENSMASH_GITHUB_API", "OPENSMASH_GITHUB_WEB", "OPENSMASH_ARENA_API", "OPENSMASH_ARENA_WEB" }.All(x => Environment.GetEnvironmentVariable(x) == "http://127.0.0.1:9"), "no release is asked for");
            check(!SetupReport.SwitchOn(), "no report is sent");
            InstallFolder.Remember(root);
            check(File.Exists(Path.Combine(root, "app-data", "project_folder.txt")), "which install opens next is noted in the package's own folder");
        }
        finally
        {
            for (int i = 0; i < names.Length; i++) Environment.SetEnvironmentVariable(names[i], before[i]);
            Directory.Delete(root, true);
            TestBuild.Begin(root);   // (gone: the other checks are an ordinary launcher's)
        }
    }
}
