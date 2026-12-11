#!/bin/sh
# The plugin's PreToolUse hook (hooks.json), on each shell command, file edit or write, MCP tool call, Agent call and
# subagent's final report: in a session started in a place of a CranePM project, a worker session's call that reaches
# beyond this machine, that git cannot restore, that lands a branch (`cranepm merge`) or moves main from git, or that
# edits a file outside its worktree is refused before it runs, by `cranepm check-action`, which holds what is refused and why, and marks each
# other shell command of a worker's, which the plugin's shell prefix (shell-prefix.sh) then holds. A worker is a subagent, which Claude Code
# names in the hook's input (agent_id), or a session started with CRANEPM_WORKER set. The session the human works in
# reaches `cranepm check-action` only with its Agent calls, and only where the place turns dispatch on (dispatch_on),
# so its launch of a worker is held to the place's run; its other calls, and all of them where dispatch is off, pass
# here without cranepm being run. Where the hold is on, each shell command of that session's makes a pass, the
# hook's input as given, which the shell prefix reads (cranepm/cli/hold.py `held`), so the command runs as given in a
# folder a subagent's mark waits for (leave_pass). When cranepm is not on PATH, a call that would reach it is refused, since the guard
# cannot read it. A subagent's final report, its SubagentHandback call, goes to `cranepm check-action` from any
# session, so a worker that hands in its report leaves its run's count of the workers still running; it is never
# refused, and passes where cranepm is not on PATH.

here=${CLAUDE_PROJECT_DIR:-$PWD}
. "${CLAUDE_PLUGIN_ROOT}/hooks/place.sh"
in_place "$here" || exit 0
input=$(cat)

# The pass of the session's shell command, where the hold is on, the prefix the plugin's by an absolute path and
# Seatbelt here (cranepm/cli/hold.py `hold_on` and `can_hold`), and its folder beside the guard's marks
# (cranepm/cli/hold.py PASSES); each pass older than PASS_MINUTES, which no prefix took, goes first. It never stops
# the call: a pass that cannot be written is left out.
PASS_MINUTES=60
leave_pass() {
  case ${CLAUDE_CODE_SHELL_PREFIX:-} in
    /hooks/shell-prefix.sh | /*/hooks/shell-prefix.sh) ;;
    *) return 0 ;;
  esac
  [ -x /usr/bin/sandbox-exec ] || return 0
  passes=${XDG_STATE_HOME:-$HOME/.local/state}/cranepm/passes
  mkdir -p "$passes" 2>/dev/null || return 0
  find "$passes" -type f -mmin +"$PASS_MINUTES" -delete 2>/dev/null
  pass=$(mktemp "$passes/XXXXXXXX" 2>/dev/null) || return 0
  printf '%s' "$input" > "$pass" 2>/dev/null
  return 0
}

case $input in
  *'"tool_name":"SubagentHandback"'* | *'"tool_name": "SubagentHandback"'*)
    command -v cranepm >/dev/null 2>&1 || exit 0
    printf '%s' "$input" | cranepm check-action
    exit 0 ;;
esac
case $input in
  *'"agent_id"'*) who="a worker session" ;;
  *) if [ -n "${CRANEPM_WORKER:-}" ]; then
       who="a worker session"
     else
       case $input in
         *'"tool_name":"Bash"'* | *'"tool_name": "Bash"'*) leave_pass ;;
       esac
       dispatch_on || exit 0
       case $input in
         *'"tool_name":"Agent"'* | *'"tool_name": "Agent"'*) who="this session's launch of an agent, where dispatch is on" ;;
         *) exit 0 ;;
       esac
     fi ;;
esac
if ! command -v cranepm >/dev/null 2>&1; then
  echo "Refused to $who: cranepm is not on PATH, so CranePM's guard cannot check this call." >&2
  exit 2
fi
printf '%s' "$input" | exec cranepm check-action
