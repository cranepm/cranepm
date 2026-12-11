#!/bin/sh
# The plugin's PermissionDenied hook (hooks.json), on an Agent or Bash call Claude Code's auto mode refused: in a
# session started in a place of a CranePM project, a lead's refused launch of a worker holds that worker's task on a
# decision task of the maintainer's that names the refusal and its reason, so the run goes on with its other tasks,
# and a worker's refused shell command has the mark the guard (guard.sh) left for it taken away, so no mark waits for
# a call that never runs; `cranepm run record-refusal` holds what it does and why. Outside a place, or when cranepm is
# not on PATH, it does nothing.

here=${CLAUDE_PROJECT_DIR:-$PWD}
. "${CLAUDE_PLUGIN_ROOT}/hooks/place.sh"
in_place "$here" || exit 0
command -v cranepm >/dev/null 2>&1 || exit 0
exec cranepm run record-refusal
