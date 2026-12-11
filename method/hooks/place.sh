# Sourced by the plugin's hooks: in_place, whether the folder $1 or one above it holds a CranePM marker,
# `.cranepm`, so the folder is in a place of a CranePM project; and dispatch_on, whether the place turns dispatch
# on, CRANEPM_DISPATCH being `on`, blanks around it aside, in the environment the place's local Claude Code settings
# give each hook, as the guard reads it (cranepm/cli/guard.py `dispatch_on`).
in_place() {
  dir=$1
  while :; do
    if [ -f "$dir/.cranepm" ]; then return 0; fi
    if [ "$dir" = / ] || [ "$dir" = . ]; then return 1; fi
    dir=$(dirname "$dir")
  done
}

dispatch_on() {
  [ "$(printf '%s\n' "${CRANEPM_DISPATCH:-}" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')" = on ]
}
