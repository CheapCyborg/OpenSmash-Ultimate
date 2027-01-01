// Written by python tools/repo/settings.py --write from engine/include/engine/settings.inc: change that, not this file.
namespace OpenSmash.Core
{
    static partial class SavedSettings
    {
        // (its name; the file and key before settings.ini, "" a file of one line; the game's own value)
        static readonly Row[] Rows =
        {
            new("general.language", "display.ini", "language", "auto"),
            new("general.menu_language", "display.ini", "ui_language", "auto"),
            new("general.show_advanced", "display.ini", "show_advanced", "0"),
            new("display.window", "display.ini", "window", "windowed"),
            new("display.width", "display.ini", "width", "1280"),
            new("display.height", "display.ini", "height", "720"),
            new("display.pacing", "display.ini", "pacing", "clock"),
            new("display.frame_rate", "display.ini", "frame_rate", "60"),
            new("display.motion", "display.ini", "motion", "off"),
            new("display.latency", "display.ini", "latency", "3"),
            new("display.low_latency", "display.ini", "low_latency", "1"),
            new("display.hide_cursor", "display.ini", "hide_cursor", "1"),
            new("display.overlay", "display.ini", "overlay", "1"),
            new("display.overlay_scale", "display.ini", "overlay_scale", "1"),
            new("display.net_ping", "display.ini", "net_ping", "1"),
            new("display.gpu", "display.ini", "gpu", "auto"),
            new("display.render_scale", "display.ini", "render_scale", "1"),
            new("display.renderer", "display.ini", "renderer", "auto"),
            new("display.aspect", "display.ini", "aspect", "16:9"),
            new("display.view", "display.ini", "view", "hybrid"),
            new("display.timer", "display.ini", "timer", "right"),
            new("display.ultrawide_online", "display.ini", "experimental_ultrawide_online", "0"),
            new("audio.volume", "display.ini", "volume", "100"),
            new("online.server", "online_server.txt", "", ""),
            new("online.name", "online_name.txt", "", ""),
            new("online.direct", "online_direct.txt", "", "on"),
            new("online.rooms_relay", "online_rooms_relay.txt", "", "on"),
            new("online.protocol", "online_protocol.txt", "", ""),
            new("online.rollback", "online_rollback.txt", "", "on"),
            new("online.delay", "online_delay.txt", "", "auto"),
            new("online.max_ping", "online_max_ping.txt", "", "off"),
            new("online.region", "server_region.txt", "", "auto"),
            new("online.official_lobby", "official_lobby.txt", "", ""),
            new("mods.hot_reload_assets", "launcher.ini", "hot_reload_mod_assets", "0"),
        };
        static readonly string[] Head =
        {
            "; What you set in OpenSmash: the launcher and the game's menu (Esc) write it, and you can.",
            "; A setting that is not here is the game's default. All of them: docs/reference/settings.md",
            "; A comment needs a line of its own.",
        };
    }
}
