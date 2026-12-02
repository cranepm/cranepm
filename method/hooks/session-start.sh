#!/bin/sh
# The plugin's start-up hook (hooks.json), run once for each part it prints, as its one argument names:
# `principles` or `brief`. Claude Code caps each hook's output alone, so a long brief leaves the
# principles whole. In a session started in a place of a CranePM project, the folder or one above it
# holding the marker `.cranepm`, `principles` prints the working principles whole, unless a CLAUDE.md
# the session loads already imports them, and then who holds the work in CranePM; `brief` prints the
# project's brief, `cranepm brief --here`, or says plainly that cranepm is not on PATH. Elsewhere both
# print nothing.

# The session's folder: the project's, as Claude Code passes it, else the folder the hook runs in.
here=${CLAUDE_PROJECT_DIR:-$PWD}

# Whether $1 or a folder above it holds a CranePM marker.
in_place() {
  dir=$1
  while :; do
    if [ -f "$dir/.cranepm" ]; then return 0; fi
    if [ "$dir" = / ] || [ "$dir" = . ]; then return 1; fi
    dir=$(dirname "$dir")
  done
}

# Whether the CLAUDE.md at $1 imports a working-principles.md that exists: an `@` line outside a fenced
# block, its path read as Claude Code reads it (~/ for the home folder, else relative to the file).
imports() {
  [ -f "$1" ] || return 1
  base=$(dirname "$1")
  awk '/^[[:space:]]*(```|~~~)/ { fenced = !fenced; next }
       !fenced && /^@[^[:space:]]*working-principles\.md[[:space:]]*$/ { sub(/^@/, ""); sub(/[[:space:]]+$/, ""); print }' "$1" |
  {
    while IFS= read -r path; do
      case $path in
        "~/"*) path="$HOME/${path#??}" ;;
        /*) ;;
        *) path="$base/$path" ;;
      esac
      if [ -f "$path" ]; then exit 0; fi
    done
    exit 1
  }
}

# Whether a CLAUDE.md the session loads imports the working principles: the user's, in the config
# Claude Code reads, and each project one from the session's folder up.
imported() {
  imports "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/CLAUDE.md" && return 0
  dir=$here
  while :; do
    for file in CLAUDE.md .claude/CLAUDE.md CLAUDE.local.md; do
      imports "$dir/$file" && return 0
    done
    if [ "$dir" = / ] || [ "$dir" = . ]; then return 1; fi
    dir=$(dirname "$dir")
  done
}

in_place "$here" || exit 0
case $1 in
  principles)
    if ! imported; then
      cat "${CLAUDE_PLUGIN_ROOT}/working-principles.md" && echo
    fi
    cat "${CLAUDE_PLUGIN_ROOT}/in-cranepm.md" ;;
  brief)
    if command -v cranepm >/dev/null 2>&1; then
      cd "$here" && exec cranepm brief --here
    fi
    echo "This folder is in a CranePM project, but the cranepm command is not on PATH, so the session starts without the project's brief. Install CranePM where this agent tool can run it, then run cranepm brief --here." ;;
  *)
    echo "session-start.sh: give principles or brief" >&2
    exit 2 ;;
esac
