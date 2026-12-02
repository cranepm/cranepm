"""`python -m cranepm`: the command line, run by the interpreter that names it; the hooks CranePM writes call it this way
(cranepm/cli/hook.py)."""

from .cli.main import main

raise SystemExit(main())
