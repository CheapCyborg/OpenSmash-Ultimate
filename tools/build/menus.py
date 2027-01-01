"""The way through the game's menus to a fight, as presses for SSBU_SEQ and SSBU_SEQ2 (engine/input/input_seq.h). The one copy
of it: whoever starts a fight without a person takes it from here.

The presses follow the screen the game says it is on, not a clock: a slow start changes nothing, and what was to
lead to the match stops at the moment it is set up, so that no press is left for the fight."""

# a select screen takes presses once it is drawn whole, which its number of draw calls says; half a second of them
READY = {"CharaSelectScene": "@draws:2500-9000/30", "StageSelectScene": "@draws:300-450/30"}
SELECT = f"@screen:CharaSelectScene {READY['CharaSelectScene']} 60"
# a new save, once to the main menu: X too, for the announcements it shows there, and by what is drawn, as they lie over that screen
NEW_SAVE = "@movie 20 @until:900-9000/8:A+X/24 480"
TO_SELECT = "@untilmark:screen:CharaSelectScene:A/90"
# after a match, results first: A alone moves them on
AFTER = "@over:{n} 120 @untilmark:screen:CharaSelectScene:A/90/6"
PICK = ("SDOWN/40", "SUP/30", "A", "PLUS", "A")          # one round: the cursor from wherever it is to a fighter, and on
ROUNDS = 12


def round_of(keys, until, wait=50):
    return " ".join(f"{wait}:{k}!{until}" for k in keys)


def pick(n, first=False):
    """On the select screen of match n: any fighter, until the match is set up. The first time a cursor stands at the fighters already."""
    goal = f"match:{n}"
    first_round = round_of(("SUP/30", "SLEFT/18", "A", "PLUS", "A"), goal) + " " if first else ""
    return first_round + " ".join([round_of(PICK, goal)] * ROUNDS)


def through_results(matches=1, second=False):
    """(SSBU_SEQ, SSBU_SEQ2 or None) for SSBU_SHORTCUT=fight, where the results are all that has to be pressed through."""
    keys = " ".join([f"@over:{n} 60 @untilmark:match:{n + 1}:A/60/6" for n in range(1, matches)] + [f"@over:{matches}"])
    return keys, keys if second else None


def to_fights(matches=1, second=False):
    """(SSBU_SEQ, SSBU_SEQ2 or None): from the start of the game into `matches` fights, one after the other. Who fights is
    whoever the screens' cursors find: a debug match says it. second: player 2 is a person, who has to pick as well."""
    one = [TO_SELECT, SELECT, pick(1, True)]
    two = ["@match:1"]
    for n in range(2, matches + 1):
        one += [AFTER.format(n=n - 1), SELECT, pick(n)]
        two += [f"@over:{n - 1} 120 @untilmark:screen:CharaSelectScene:A/90/6", SELECT, pick(n)]
    return " ".join(one), " ".join(two) if second else None
