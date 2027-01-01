/* Events: what happened, said once by whoever knows, to whoever asked to be told. A core system raises an event and names nobody; a
 * feature subscribes in its own file, so taking the file out takes the feature out (docs/architecture/target-architecture.md, section 8).
 *
 *     static void discord_begin(const void *none) { (void)none; discord_start(); }
 *     ON_EVENT(EV_START, 10, discord_begin)
 *
 * A subscriber runs where the event is raised: on that thread, before event_raise returns, the lowest order first. So it must not wait,
 * and with an event raised in a fight it must not change the fight (docs/adr/0001). Two subscribers of an event never have the same
 * order (tools/repo/events.py checks it, and lists who listens to what). A subscription is for good; subscribing is allowed at any time
 * and from any thread. With no subscriber an event costs a load and a branch.
 *
 * Not events: once a frame, with the guest's registers: frame_hooks.h. The end of the program: a stage's stop (exit.h). A question
 * ("is a fight on?"): play_state.h. */
#pragma once
#include <stdint.h>

typedef enum Event {
    /* The start, in this order, on main's thread. */
    EV_OPTIONS,          /* the options and the settings are known; nothing is loaded */
    EV_START,            /* which mods run is decided; the kernel is not up */
    EV_EXPORTS,          /* the modules' names are known, and nothing is linked to them yet: rt_wrap_symbol changes what a name means */
    EV_MODULES,          /* the game's modules are in memory; no guest thread runs yet: hooks into them go in now */
    /* The game mounts its data, in this order, on its own thread. */
    EV_GAME_LOADED,      /* EvGuest: before any plugin or mod */
    EV_PLUGINS_LOADING,  /* EvGuest: there are plugins, and the first is about to load */
    EV_MODS_LOADING,     /* before the native mods' folders are read */

    EV_MODULE_LOADED,    /* EvModule: a module the game loaded later is linked and has run its initialiser */
    /* A match. The game's thread. */
    EV_MATCH_SETUP,      /* a match is being set up, before it loads */
    EV_MATCH_START,      /* MatchStart (match.h): its first fight began. Not raised where nothing reads the fight (match.h says when) */
    EV_FIGHT_START,      /* a fight begins that the rollback core watches: a match's first, its sudden death's, or one played here alone. Before EV_MATCH_START */
    EV_FIGHT_OVER,       /* it is over, and its report is written. A match may go on with a sudden death */
    EV_MATCH_END,        /* MatchEnd (match.h): an online match is over, no sudden death to follow */
    EV_ONLINE_MENUS,     /* EvGuest: a frame's end outside a fight, with rollback set up for online play */
    EV_FIGHTER_FRAME,    /* EvFighter: a fighter's status ran (only where the plugins' line callbacks are hooked) */
    EV_FIGHTER_STATUS,   /* EvStatus: the first fighter's status and motion this frame (only while the frame line is watched) */
    EV_PICTURE_ASKED,    /* EvPicture: the game asks for a fighter's picture. Any thread */
    EV_MATCH_RECORDS,    /* the fighters' records of a match are about to be made (only with new characters, or a test player) */

    EV_ROOM,             /* EvRoom: the player's Local Wireless room, once a second. The room's thread */
    EV_PICTURE_SHOWN,    /* a picture was given to the renderer. The vsync thread, at every refresh */
    EV_NOTICE,           /* EvNotice: words for the player, over the picture for a while. Any thread */
    EV_ARENA_NOTE,       /* EvArenaNote: whether the people in this arena can play and watch with rollback; said again twice a second */
    EVENTS
} Event;

struct Cpu;
typedef struct EvGuest { struct Cpu *c; unsigned frame; } EvGuest;   /* (frame: EV_ONLINE_MENUS' count of them) */
typedef struct EvModule { const char *name; uint64_t base; } EvModule;
typedef struct EvFighter { const char *name; int costume; } EvFighter;
typedef struct EvStatus { int status; uint64_t motion; } EvStatus;
typedef struct EvPicture { uint64_t chara; unsigned colour, kind; } EvPicture;
typedef struct EvRoom { int in, players, most; uint32_t host; } EvRoom;   /* (host: its address, 0 outside a room) */
typedef struct EvNotice { const char *text; unsigned ms; const char *more; } EvNotice;   /* (in English: whoever shows it translates it; ms: from its first draw; more: a line below it, names, shown as they are, or NULL) */
typedef struct EvArenaNote { const char *text; int kind; } EvArenaNote;   /* (NULL: no note; kind: 0 red, 1 green, 2 grey) */

typedef void EventFn(const void *what);
typedef struct Subscriber { int order; EventFn *fn; struct Subscriber *next; } Subscriber;

/* s must last as long as the program. The same one twice counts once. */
void event_subscribe(Event event, Subscriber *s);
/* what: the structure named beside the event, or NULL for an event without one. */
void event_raise(Event event, const void *what);

/* Subscribes fn before main. */
#define ON_EVENT(event, order, fn) \
    __attribute__((constructor)) static void fn##_subscribes(void) { static Subscriber s = {order, fn, 0}; event_subscribe(event, &s); }
