#!/usr/bin/env bash
# Starts the game built here by tools/linux/install.sh, offline never going online.
# The log goes to build/play.log and this terminal.
# (The launchers of the Linux package in tools/linux/bundle, run for this folder.)
root="$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd -P)"
[ -f "$root/tools/linux/container.sh" ] && . "$root/tools/linux/container.sh" && container_run "$root" bash "$root/tools/linux/play-offline.sh" "$@"   # (set up in a container: on in it)
export SSBU_GAME_DIR="$root" SSBU_EXE=build-linux/ssbu SSBU_DEPS_HINT="bash tools/linux/install.sh"
exec bash "$root/tools/linux/bundle/run-offline.sh" "$@"
