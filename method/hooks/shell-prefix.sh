#!/bin/sh
# Claude Code's shell prefix, once the setting CLAUDE_CODE_SHELL_PREFIX names this file, as manual/onboard.md says:
# Claude Code runs each command line it spawns as `shell-prefix.sh '<line>'`. A worker's shell command, which CranePM's guard marked in its
# PreToolUse hook, runs with its writes held to its worktree, by `cranepm shell-prefix` (cranepm/cli/hold.py, which
# holds what is held and why), as does any command in a folder a mark waits for but `cranepm` alone and the session's
# own command, for which the plugin's PreToolUse hook (guard.sh) left a pass; every other line runs as given: a hook,
# the status line or an MCP server's start, which Claude Code marks as its own, by /bin/sh, as Claude Code runs them
# without a prefix, and any other command, the human's among them, by the user's shell. Only while a mark waits for its own working folder, in the folder of
# the marks that mirrors that folder's real path, does a command start cranepm, so a mark left by a refused call
# slows no other folder's commands; where cranepm is not on PATH it runs as given.

case ${AI_AGENT:-} in
  *_harness) exec /bin/sh -c "$1" ;;
esac
holds=${XDG_STATE_HOME:-$HOME/.local/state}/cranepm/holds
for any in "$holds"/*; do
  if [ -e "$any" ] && command -v cranepm >/dev/null 2>&1; then
    for mark in "$holds$(pwd -P)"/*; do
      [ -f "$mark" ] && exec cranepm shell-prefix "$1"
    done
  fi
  break
done
case ${SHELL:-} in
  /*) [ -x "$SHELL" ] && exec "$SHELL" -c "$1" ;;
esac
exec /bin/sh -c "$1"
