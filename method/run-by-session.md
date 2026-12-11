A request to run it is run by this session itself, since this place turns dispatch on: it claims the
run with `cranepm run start` before it starts any worker, as the plugin refuses its launch of a worker
outside a claimed run, so a stop or a halt reaches every worker; it chooses, starts and stops the
workers, and holds the work they find, by the steps of the plugin's lead,
`${CLAUDE_PLUGIN_ROOT}/agents/lead.md`; it lands each branch with `cranepm merge` where the lead would
report; and once no worker runs, it ends the run with `cranepm run end`. The lead, `cranepm:lead`, runs
those steps as a subagent only when asked for by name.
