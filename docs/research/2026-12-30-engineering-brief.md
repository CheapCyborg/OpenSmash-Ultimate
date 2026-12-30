# OpenSmash | Plan the engineering foundation after the Ranked proof

Work in Plan Mode as the principal engineer reviewing my independent OpenSmash fork. I’ve completed a working local Ranked proof of concept. Our next job is to make the codebase easier to build, change, test and maintain while protecting that result. Read the companion OpenSmash-Engineering-Proposal.md if supplied. Treat its findings as leads and check them against this checkout.

**This turn is read-only research and planning.** Return the plan in chat. Do not write files, update docs, create branches or tags, install dependencies, build, start services, run tests or change the working tree. Use read-only repository inspection and public source lookups. Stop for approval after the proposal. Do not execute earlier instructions to start Phase 1.

## Preserve the product direction

This is a separate installation and an independent fork. Breaking changes are acceptable. We do not need to migrate old installations or keep old clients working. We do want to be able to bring in useful upstream runtime changes later.

The destination is one client with Arena’s competitive capabilities integrated into OpenSmash. Players must be able to select modes, play, see results and requeue inside the game with a controller. Standard Quickplay retains regular rules. Competitive Ranked and Unranked share a ruleset with different rating policies. Keep mode, rules, pairing, rollback and referee authority distinct. Preserve the replaceable ladder decision. Quickplay is a possible pairing implementation. The desktop launcher must not be required to authorize the next round.

Longer term, the current launcher may inspire the in-game frontend and Launcher V2 may become the desktop launcher. Defer the UI overhaul, merging that branch, new multiplayer features and production server work. Focus on the engineering foundation first.

## 1. Establish what actually works

Read applicable AGENTS.md, docs/STATUS.md, the unified-client proposal and relevant ADRs. Inspect the current branch, HEAD, diff and untracked files without disturbing them. Locate the actual working proof even if the branch or documents have changed. Earlier context points to feat/ranked-poc based on 7ddc7d11. Verify this instead of assuming it.

Trace the local two-instance runner, lobby server, referee, match handoff and result reporting. Separate my reported success from checked-in proof, stale notes, automated checks and anything you have independently verified. Identify dependencies outside the repo and any uncommitted files needed to reproduce it. Do not expose credentials or personal paths.

Specify how we should capture a recoverable baseline after approval. Include a proposed branch or tag point only if the evidence supports it, exact commands drawn from this checkout, prerequisites, expected observations, relevant logs and an unambiguous pass/fail criterion for both clients and the referee. Include ordinary non-ranked launch. If a detail is missing, label it unknown.

Check whether earlier issues remain, including incompatible pairing closing the game, a lone disconnect report awarding a win, Windows-only reporting and Ranked variables leaking into normal launches. Treat these as investigation items. Separate existing defects from refactor regressions.

## 2. Compare implementations at source level

Use pinned references where possible. Cite relevant paths and functions. If access fails, mark the limitation and keep going with the available evidence.

- https://github.com/adriadam10/mkw-recomp/tree/6373597e — tools/build/build.py (runtime_sources and game_id), runtime/core/boot/gamelib.c, runtime/plugin/ and tests/runtime/. Study source discovery, build identity, generated-library checks and tests that mirror subsystem ownership.
- https://github.com/CyriacFR/Kalamar/tree/854d015d — engine/runtime/auto_match.c (status_write, wait_command, round_reset) and launcher/src-tauri/src/automatch.rs. Study round state, status and verdict contracts. Keep player control in-game.
- https://github.com/peiikai/LASRecomp/tree/f637469b — runtime/main.c (rt_request_reboot and teardown), runtime/rando.h, Makefile and tools/test_build_cache.py. Distinguish ordinary requeue from guest reboot. Investigate fast runtime validation.
- https://github.com/OpenSmash-Ultimate/OpenSmash-Ultimate/tree/7ddc7d11 — compare the actual fork to its starting point. Do not replace local evidence with newer upstream behavior.

For each useful pattern show the problem, what OpenSmash already does, the smallest improvement, risk, validation and a verdict of adopt, adapt, retain, defer or reject. Identify shared ancestry where it matters. No vendoring or copying implementations.

## 3. Audit build assumptions before proposing file moves

Trace tools/recomp.py, tools/game_dll.py, tools/build_game.py, tools/linux/build_linux.py, tools/mac/build_mac.py, tools/dev/runtime_compile_check.py, runtime/host.c, runtime/game_dll.h, CI, tests, cache keys and packaging. Check actual paths in the fork.

Investigate top-level scans, filename filters, HLE and wrapper discovery, platform exclusions, test-only files, header dependencies, duplicate object basenames and hardcoded paths. Check whether runtime/ and ssbu-recomp/runtime/ serve different purposes before proposing consolidation.

Design a shared, deterministic source inventory with explicit platform and build-role rules. Keep independent coverage checks capable of detecting omissions even if the inventory itself is wrong. Outline tests for nested sources and headers, same-named files in different folders, excluded files and unchanged game-facing symbols. Compare old and new source lists, object sets and generated interfaces before any real moves.

Evaluate the existing --game-dll and synthetic runtime checks. Propose measurements for clean, no-change, runtime-only, launcher-only and header-change builds. Identify which artifacts must be regenerated or relinked and why. Do not assume a faster build or recommend changing defaults without measurements.

## 4. Propose the smallest practical migration

Map current paths to proposed owners for the runtime, Smash-specific features, generated code, launcher, build tools, tests, docs and artifacts. Identify the first low-risk subsystem to move and prove why it is suitable. Keep mechanical moves separate from behavior changes. Trace script callers before recommending retirement. Favor a small set of contributor commands over replacing working tools.

Show how we can eventually extract competitive policy and result handling from rollback without changing the verified match. Identify state that survives across matches, what must reset and how to test two consecutive matches, incompatible pairing, late or duplicate verdicts and a normal launch after Ranked. Mark expanded scenarios as future checks unless already verified.

Avoid assuming we need a public plugin API, a new build system, one DLL per feature, a new IPC service or a complete runtime rewrite. Explain what concrete finding would justify each major addition you recommend.

## Deliver the review and stop

1. Lead with your recommendation and the biggest risk to the working proof.
2. Give a baseline preservation checklist and an evidence-backed comparison table.
3. Show the build dependencies and a compact current-to-proposed folder map.
4. Propose a phased roadmap with dependencies, verification, rollback and explicit exclusions. Keep the working match as a regression check at every material milestone.
5. Detail the first three small pull requests. Name affected files, expected behavior, acceptance checks and what should remain untouched. Make the first one independently reviewable.
6. Identify the minimal updates eventually needed to STATUS, research and ADRs. Avoid duplicating documents. Flag any earlier decision that conflicts with the demonstrated result.
7. End with the exact scope you recommend authorizing next and only questions that genuinely block it.

Keep the output focused on choices we need to make. No implementation or documentation edits until I approve a specific milestone.
