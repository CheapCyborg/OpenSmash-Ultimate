/* Ranked (SSBU_COMPETITIVE=1): each finished Quickplay match is told to a referee, by both games, and the referee's verdict and
 * the new rating are shown over the results screen.
 *
 * PROOF OF CONCEPT. SSBU_RANKED_REFEREE=127.0.0.1:<port> names the referee (tools/dev/ranked_referee.py); an address that is not
 * this PC is refused, so nothing here can reach the real ladder, and no account ticket is ever sent. Without it ranked matches
 * are played and rated by nobody. A real referee sits at the lobby, sees the match's traffic itself and knows the players by
 * their tickets: this one believes what both games say when they agree.
 *
 * The game says what it saw, never a rating: the rule's hash as read back at the fight's start, the end, each player's fighter,
 * stocks and place, and the fight's hashes every MATCH_CHECK_EVERY frames. Answers are text: a state ("wait", "recorded",
 * "forfeit", "nocontest", "void"), then a line to show. "wait": the other game has not reported, asked again a second later. */
#define _CRT_SECURE_NO_WARNINGS
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "include/engine/setting.h"
#include "core/events.h"
#include "game/competitive/net_ranked.h"

int ranked_referee_port(const char *where) {
    static const char *const HERE[] = {"127.0.0.1:", "localhost:"};
    for (int i = 0; where && i < 2; i++) {
        size_t n = strlen(HERE[i]);
        if (strncmp(where, HERE[i], n)) continue;
        char *end; long p = strtol(where + n, &end, 10);
        return end != where + n && !*end && p > 0 && p < 65536 ? (int)p : 0;
    }
    return 0;
}

#ifdef _WIN32
#include <windows.h>
#include <winhttp.h>
#pragma comment(lib, "winhttp.lib")
#include "game/discord/net_discord_core.h"

int account_nsa_hex(char out[17]);                       /* hle_env.c */
void menu_toast_for(const char *text, unsigned ms);      /* gpu_menu.c */
int rb_match_checks(uint32_t *out, int cap);             /* hle_rb_core.c */
#define QUICKPLAY 14       /* (MatchEnd.mode) */
#define ASK_FOR_MS 40000   /* (the referee decides alone 20 s after the first report) */

typedef struct { MatchPlayed m; long long desyncs, resyncs; int have_rule; uint32_t rule; char stage[24]; int n; uint32_t check[RANKED_CHECKS]; } Job;
static int port;

/* the answer's text (cap), its HTTP status; 0 when there was none */
static DWORD ask(const wchar_t *verb, const wchar_t *path, const char *body, char *out, size_t cap) {
    DWORD status = 0, sl = sizeof status, got = 0, n = 0;
    out[0] = 0;
    HINTERNET s = WinHttpOpen(L"OpenSmash", WINHTTP_ACCESS_TYPE_NO_PROXY, WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0), c = NULL, r = NULL;
    if (!s) return 0;
    WinHttpSetTimeouts(s, 2000, 2000, 3000, 3000);
    DWORD len = body ? (DWORD)strlen(body) : 0;
    if ((c = WinHttpConnect(s, L"127.0.0.1", (INTERNET_PORT)port, 0)) &&
        (r = WinHttpOpenRequest(c, verb, path, NULL, WINHTTP_NO_REFERER, WINHTTP_DEFAULT_ACCEPT_TYPES, 0)) &&
        WinHttpSendRequest(r, body ? L"Content-Type: application/json\r\n" : WINHTTP_NO_ADDITIONAL_HEADERS, body ? (DWORD)-1L : 0, (void *)body, len, len, 0) &&
        WinHttpReceiveResponse(r, NULL)) {
        WinHttpQueryHeaders(r, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER, WINHTTP_HEADER_NAME_BY_INDEX, &status, &sl, WINHTTP_NO_HEADER_INDEX);
        while (got + 1 < cap && WinHttpReadData(r, out + got, (DWORD)(cap - 1 - got), &n) && n) got += n;
        out[got] = 0;
    }
    if (r) WinHttpCloseHandle(r);
    if (c) WinHttpCloseHandle(c);
    WinHttpCloseHandle(s);
    return status;
}
static void me(char player[17]) { char nsa[17]; while (!account_nsa_hex(nsa)) Sleep(500); discord_player_id(nsa, player); }

static DWORD WINAPI report_thread(LPVOID arg) {
    Job *j = arg;
    static char data[4096], body[8192], answer[1024];   /* (one report at a time: lock) */
    static SRWLOCK lock = SRWLOCK_INIT;
    char player[17];
    me(player);
    AcquireSRWLockExclusive(&lock);
    size_t k = results_match_data(&j->m, data, sizeof data);
    if (k) {
        size_t b = (size_t)snprintf(body, sizeof body, "{\"player\":\"%s\",\"rule\":\"%08x\",\"stage\":\"%s\",\"desyncs\":%lld,\"resyncs\":%lld,\"match\":%s,\"checks\":[",
                                    player, j->have_rule ? j->rule : 0, j->stage, j->desyncs, j->resyncs, data);
        for (int i = 0; i < j->n && b < sizeof body - 32; i++) b += (size_t)snprintf(body + b, sizeof body - b, "%s%u", i ? "," : "", j->check[i]);
        snprintf(body + b, sizeof body - b, "]}");
        fprintf(stderr, "[ranked] result: %s\n", body);
        ULONGLONG t0 = GetTickCount64();
        DWORD status = 0;
        for (;;) {
            status = ask(L"POST", L"/ranked/result", body, answer, sizeof answer);
            if ((status && status != 200) || (status == 200 && strncmp(answer, "wait", 4)) || GetTickCount64() - t0 > ASK_FOR_MS) break;
            Sleep(1000);
        }
        char *text = strchr(answer, '\n');
        if (status == 200 && text && strncmp(answer, "wait", 4)) {
            *text++ = 0;
            fprintf(stderr, "[ranked] verdict: %s: %s\n", answer, text);
            menu_toast_for(text, 15000);
        } else {
            fprintf(stderr, "[ranked] no verdict (HTTP %lu: %s)\n", status, answer);
            menu_toast_for("Ranked: the referee did not answer, this match is not rated", 10000);
        }
    }
    ReleaseSRWLockExclusive(&lock);
    free(j);
    return 0;
}
/* (game thread, the fight over) a ranked match this game just played, queued for the referee; shows its verdict when it comes */
static void ranked_match_end(const void *what) {
    const MatchEnd *e = what;
    if (!port || !e->rollback || e->mode != QUICKPLAY) return;
    Job *j = calloc(1, sizeof *j);
    if (!j) return;
    results_of_match(e, &j->m); j->desyncs = e->desyncs; j->resyncs = e->resyncs;
    j->have_rule = competitive_rule_last(&j->rule);
    snprintf(j->stage, sizeof j->stage, "%s", competitive_stage());
    j->n = rb_match_checks(j->check, RANKED_CHECKS);
    HANDLE th = CreateThread(NULL, 0, report_thread, j, 0, NULL);
    if (th) CloseHandle(th); else free(j);
}
ON_EVENT(EV_MATCH_END, 30, ranked_match_end)
static DWORD WINAPI hello_thread(LPVOID arg) {
    (void)arg;
    char player[17], answer[512]; wchar_t path[64];
    me(player);
    swprintf(path, 64, L"/ranked/me?player=%hs", player);
    DWORD status = ask(L"GET", path, NULL, answer, sizeof answer);
    fprintf(stderr, "[ranked] the referee at 127.0.0.1:%d: HTTP %lu: %s\n", port, status, answer);
    menu_toast_for(status == 200 ? answer : "Ranked: no referee, matches are not rated", 8000);
    return 0;
}
static void ranked_start(const void *none) {
    (void)none;
    if (!competitive_on()) return;
    const char *e = setting(SSBU_RANKED_REFEREE);
    if (!e || !*e) { fprintf(stderr, "[ranked] no referee (SSBU_RANKED_REFEREE): matches are played, not rated\n"); return; }
    if (!(port = ranked_referee_port(e))) { fprintf(stderr, "[ranked] SSBU_RANKED_REFEREE=%s refused: only a referee on this PC, 127.0.0.1:<port>\n", e); return; }
    HANDLE th = CreateThread(NULL, 0, hello_thread, NULL, 0, NULL);
    if (th) CloseHandle(th);
}
#else
static void ranked_start(const void *none) { (void)none; if (competitive_on()) fprintf(stderr, "[ranked] results are reported on Windows only so far\n"); }
#endif
ON_EVENT(EV_MODULES, 60, ranked_start)
