"""The scheduler: PyJobShop on OR-Tools CP-SAT places the open tasks, and the CPM passes date them,
with float over dependencies and resource links.

Each run translates the state into the solver's model (`engine.translation`) and minimizes the
objective's tiers in order (`engine.objective`): each tier is minimized, then held at the value
found while the tiers below it are minimized. The first stage starts from the translation's starting
schedule, as a complete hint: the serial placement, or the placement of a schedule generation scheme
under a priority rule (`start`; by default the parallel scheme under EDD), each a schedule of the
model. Each task's start and end come from that schedule, and every other variable from a solve of
the model with those fixed, which takes its own work limit; so the stage's search starts from a
whole solution. On a few hundred open tasks, CP-SAT looking for a first schedule on its own takes
more than the work limit, and a partial hint from a starting schedule whose tasks overlap can leave
the first stage without any schedule. Each later stage starts from the stage before's solution as a
complete hint, the same form.

The model's horizon, past which no break is modelled, can cut off a schedule the objective
prefers (`engine.translation`), so a solve whose every stage ends OPTIMAL is optimal only inside
it. When every stage does, the scheduler solves again over the proven horizon, which cuts off no
such schedule, when it is longer: the same stages under the same parameters, the first starting
from the first solve's schedule, so the second solve's schedule is the same or better tier by tier,
and the schedule it gives is the one dated. A run's schedule is proven optimal (`optimal`) when
every stage of the solve it came from ended OPTIMAL.

Deterministic: a fixed seed, a work limit in deterministic seconds per stage, never a clock limit,
and one worker, or several taking turns on one thread in a fixed order (CP-SAT's interleaved
search), never side by side. A stage that finds no solution within its work limit raises
`SolverError`; the schedule never reaches the file half solved. When the completing solve ends short
of a solution within its work limit, the first stage takes the starting schedule's starts and ends
alone as its hint.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, tzinfo

from ortools.sat.python.cp_model import CpSolver, LinearExprT

from cranepm.domain.model import State
from cranepm.engine.critical_path import _Run
from cranepm.engine.errors import SolverError
from cranepm.engine.objective import TIERS, Tier
from cranepm.engine.schedule import Schedule
from cranepm.engine.translation import Start, Translation, values


@dataclass(frozen=True)
class SolverParameters:
    """CP-SAT's parameters for every stage. `work_limit` is `max_deterministic_time`, in CP-SAT's
    deterministic seconds, which count work done and not the clock, so a run repeats exactly. Forty
    equal quarter-hour tasks spend over two of them in presolve's probing and clique work before any
    search; presolve's symmetry work takes a hundredth of one. `presolve_iterations` is how many times
    presolve runs its rules over the model, probing among them: two, where CP-SAT's default is three. On the
    plans measured a third pass bettered no stage's value, and its fixpoint loop, which counts almost no
    deterministic time, took much of a large plan's wall time.
    `workers` above one take turns under interleaved search, which repeats exactly. CP-SAT hands Ctrl-C to
    the program: catching it itself, it set the process's SIGINT back to the system default once a solve
    ended, so a later Ctrl-C killed the program with no word, where Python raises KeyboardInterrupt."""

    work_limit: float = 10.0
    random_seed: int = 0
    workers: int = 1
    presolve_iterations: int = 2

    def apply(self, solver: CpSolver) -> None:
        solver.parameters.num_workers = self.workers
        solver.parameters.interleave_search = self.workers > 1
        solver.parameters.random_seed = self.random_seed
        solver.parameters.max_deterministic_time = self.work_limit
        solver.parameters.max_presolve_iterations = self.presolve_iterations
        solver.parameters.catch_sigint_signal = False


@dataclass(frozen=True)
class StageReport:
    """What one stage of a solve did: its tier, status, value, bound and deterministic time."""

    tier: str
    status: str
    value: int
    bound: float
    deterministic_seconds: float


class PyJobShopScheduler:
    """Places the open tasks with PyJobShop on CP-SAT and dates them with the CPM passes (module
    docstring). `tiers` is the objective, highest first; `translation` builds the solver's model;
    `start` names the starting schedule (`engine.translation.Start`). `stages` holds the last run's
    stage reports, and `completion` its completing solve's; `proving` holds the stage reports of its
    solve over the proven horizon, empty when that did not run, and `proving_completion` that
    solve's completing solve's report."""

    translation: type[Translation] = Translation

    def __init__(self, parameters: SolverParameters = SolverParameters(), attended_with: str = "human",
                 tiers: Sequence[Tier] = TIERS, start: Start = ("parallel", "edd")) -> None:
        self.parameters = parameters
        self.start = start
        self.attended_with = attended_with
        self.tiers = tuple(tiers)
        self.stages: list[StageReport] = []  # pragma: no mutate (each solve sets it afresh)
        self.completion: StageReport | None = None  # pragma: no mutate (each solve sets it afresh)
        self.proving: list[StageReport] = []  # pragma: no mutate (each run sets it afresh)
        self.proving_completion: StageReport | None = None  # pragma: no mutate (each run sets it afresh)

    def schedule(self, state: State, data_date: datetime, zones: Mapping[str, tzinfo]) -> Schedule:
        run = _Run(state, data_date, zones, self.attended_with)
        tr = self.translation(run, self.start)
        solved = self._solve(tr, run.human_zone)
        self.proving, self.proving_completion = [], None
        if self.stages and all(st.status == "OPTIMAL" for st in self.stages):
            horizon = tr.proven_horizon()
            if horizon > tr.horizon:  # pragma: no mutate (equivalent at `>=`: over the same horizon the second solve is the first again, from its own optimum)
                wide = self.translation(run, horizon=horizon)
                wide.starting = {i: (s + tr.dd, e + tr.dd) for i, (s, e) in solved.items()}
                first, completion = self.stages, self.completion
                solved = self._solve(wide, run.human_zone)
                self.proving, self.proving_completion = self.stages, self.completion
                self.stages, self.completion = first, completion
        start, finish, placement = tr.placement(solved)
        return run.dated(start, finish, placement)

    def provisional(self, state: State, data_date: datetime, zones: Mapping[str, tzinfo]) -> Schedule:
        """The schedule of the starting placement alone, dated by the CPM passes with no solve: the
        schedule the first stage starts from, a placement of the current state in a fraction of a second,
        not yet optimized by any tier (`cranepm.cli.scheduling` shows it, marked, while a solve runs)."""
        run = _Run(state, data_date, zones, self.attended_with)
        tr = self.translation(run, self.start)
        start, finish, placement = tr.placement({i: (s - tr.dd, e - tr.dd) for i, (s, e) in tr.starting.items()})
        return run.dated(start, finish, placement)

    @property
    def optimal(self) -> bool:
        """Whether the last run's schedule is proven optimal (module docstring)."""
        last = self.proving or self.stages
        return bool(last) and all(st.status == "OPTIMAL" for st in last)

    def _solve(self, tr: Translation, zone: tzinfo) -> dict[str, tuple[int, int]]:
        """Each modelled task's solved (start, end), relative to the data date, the stages minimized in turn."""
        model = tr.model
        terms: list[tuple[str, LinearExprT]] = []
        for tier in self.tiers:
            term = tier.term(tr, zone)
            if term is not None:
                terms.append((tier.name, term))
        self.stages = []
        self.completion = None
        if not terms:
            return {}
        self._start_from(tr)
        for k, (name, term) in enumerate(terms):
            model.minimize(term)
            solver = CpSolver()
            self.parameters.apply(solver)
            status = solver.solve(model)
            status_name = solver.status_name(status)
            if status_name not in ("OPTIMAL", "FEASIBLE"):
                raise SolverError(f"no schedule within the work limit of {self.parameters.work_limit:g} deterministic "
                                  f"seconds: the {name} stage ended {status_name}")
            value = round(solver.objective_value)
            self.stages.append(StageReport(name, status_name, value, solver.best_objective_bound,
                                           solver.deterministic_time))
            if k < len(terms) - 1:  # pragma: no mutate (equivalent: a bound and hint after the last stage reach no solve)
                model.add(term <= value)
                model.clear_hints()  # type: ignore[no-untyped-call]
                for idx in range(len(model.proto.variables)):
                    var = model.get_int_var_from_proto_index(idx)
                    model.add_hint(var, solver.value(var))
        return values(list(tr.tasks.values()), solver.value)

    def _start_from(self, tr: Translation) -> None:
        """Hint every variable of the first stage's model at the translation's starting schedule,
        completed by a solve with each task's start and end fixed there (module docstring)."""
        model = tr.model
        fixed = model.clone()
        fixed.clear_objective()  # type: ignore[no-untyped-call]
        for i, task in tr.tasks.items():
            start, end = tr.starting[i]
            fixed.add(fixed.get_int_var_from_proto_index(task.start.index) == start - tr.dd)
            fixed.add(fixed.get_int_var_from_proto_index(task.end.index) == end - tr.dd)
        solver = CpSolver()
        self.parameters.apply(solver)
        status_name = solver.status_name(solver.solve(fixed))
        self.completion = StageReport("starting schedule", status_name, 0, 0.0, solver.deterministic_time)
        if status_name == "OPTIMAL":  # CP-SAT reports a model without objective that it solved as OPTIMAL, never FEASIBLE
            for idx in range(len(model.proto.variables)):
                model.add_hint(model.get_int_var_from_proto_index(idx), solver.value(fixed.get_int_var_from_proto_index(idx)))
            return
        for i, task in tr.tasks.items():
            start, end = tr.starting[i]
            model.add_hint(task.start, start - tr.dd)
            model.add_hint(task.end, end - tr.dd)
