"""Construction-time rules of the domain model: each passes on a valid case and fails on a broken one."""

from dataclasses import replace
from datetime import UTC, date, datetime, time, timedelta, timezone

import pytest

from cranepm.domain.model import (
    Availability,
    AvailabilityException,
    Deadline,
    DeadlineKind,
    Dependency,
    DomainError,
    FixedBlock,
    Group,
    Project,
    Resource,
    ResourceKind,
    State,
    Status,
    Task,
    TimeRange,
    Usage,
)
from registries import CATEGORIES, TASK_TYPES

T0 = datetime(2026, 11, 16, 14, tzinfo=UTC)
NINE_TO_FIVE = (TimeRange(time(9), time(17)),)
WEEKDAYS = (NINE_TO_FIVE,) * 5 + ((), ())


def task(**kw: object) -> Task:
    base: dict[str, object] = dict(
        id="d370knsv", parent="fx", title="T", purpose="P", acceptance_criteria="A",
        type="code", status=Status.NOT_STARTED, owner="human", hours=8,
    )
    base.update(kw)
    return Task(**base)  # type: ignore[arg-type]


def state(*tasks: Task, groups: tuple[Group, ...] = ()) -> State:
    return State(
        projects=(Project("fx", "Paper", "Why", "research"),),
        tasks=tasks, groups=groups,
        resources=(Resource("human", "Alex", ResourceKind.RENEWABLE, "hours", 1),
                   Resource("claude", "Claude usage", ResourceKind.BUDGET, "dollars", 1)),
        availabilities=(Availability("human", "America/New_York", WEEKDAYS),),
        categories=CATEGORIES, task_types=TASK_TYPES,
    )


def test_valid_inputs_construct() -> None:
    s = state(
        task(id="d370knsv", status=Status.DONE, actual_start=T0, actual_finish=T0 + timedelta(hours=8)),
        task(id="j8x8j1cf", parent="hnc9x8q1", status=Status.IN_PROGRESS, actual_start=T0, remaining_hours=4,
             dependencies=(Dependency("d370knsv", 2.0),), deadline=Deadline(T0, DeadlineKind.HARD)),
        task(id="kvksfbxw", dependencies=(Dependency("hnc9x8q1"),)),  # a dependency on a group
        groups=(Group("hnc9x8q1", "fx", "Analysis"),),
    )
    assert len(s.tasks) == 3 and len(s.groups) == 1


@pytest.mark.parametrize(
    "build",
    [
        lambda: task(id="FX-1"),  # id pattern
        lambda: task(parent="FX"),  # parent id pattern
        lambda: task(hours=1.1),  # hours off the 15-minute grid
        lambda: task(hours=-1),  # negative hours
        lambda: task(usage=(Usage("claude", 1), Usage("claude", 2))),  # one budget listed twice
        lambda: Usage("claude", -1),  # negative usage
        lambda: task(dependencies=(Dependency("fx-0", 0.1),)),  # lag off the grid
        lambda: task(dependencies=(Dependency("d370knsv"),)),  # depends on itself
        lambda: task(dependencies=(Dependency("fx-0"), Dependency("fx-0"))),  # predecessor twice
        lambda: task(parent="d370knsv"),  # its own parent
        lambda: task(remaining_hours=4),  # remaining work while not started
        lambda: task(actual_start=T0),  # actual date while not started
        lambda: task(status=Status.IN_PROGRESS, actual_start=T0),  # in progress without remaining work
        lambda: task(status=Status.IN_PROGRESS, actual_start=T0, remaining_hours=1, actual_finish=T0),
        lambda: task(status=Status.DONE, actual_start=T0),  # done without actual finish
        lambda: task(status=Status.DONE, actual_start=T0, actual_finish=T0 - timedelta(hours=1)),
        lambda: task(start_no_earlier_than=datetime(2026, 11, 16, 9)),  # naive instant
        lambda: task(start_no_earlier_than=datetime(2026, 11, 16, 9, tzinfo=timezone(timedelta(hours=-5)))),
    ],
)
def test_task_rules_reject(build: object) -> None:
    with pytest.raises(DomainError):
        build()  # type: ignore[operator]


def test_cancelled_task_may_keep_an_actual_start() -> None:
    assert task(status=Status.CANCELLED, actual_start=T0).status is Status.CANCELLED


def test_other_noun_rules_reject() -> None:
    with pytest.raises(DomainError):
        Project("Fx", "Paper", "Why", "research")
    with pytest.raises(DomainError):
        Resource("human", "Alex", ResourceKind.RENEWABLE, "hours", 0)
    with pytest.raises(DomainError):
        Deadline(datetime(2026, 11, 20), DeadlineKind.SOFT)
    with pytest.raises(DomainError):
        TimeRange(time(17), time(9))
    with pytest.raises(DomainError):
        TimeRange(time(9, 10), time(17))
    with pytest.raises(DomainError):
        FixedBlock("Dojo", T0, T0)
    with pytest.raises(DomainError):
        Availability("human", "America/New_York", WEEKDAYS[:6])
    with pytest.raises(DomainError):
        Availability("human", "America/New_York", WEEKDAYS, holidays="uk")
    with pytest.raises(DomainError):
        Availability("human", "America/New_York", WEEKDAYS,
                     exceptions=(AvailabilityException(date(2026, 11, 27)),) * 2)


@pytest.mark.parametrize(
    "broken",
    [
        lambda s: replace(s, projects=s.projects * 2),                                   # duplicate project
        lambda s: replace(s, tasks=s.tasks * 2),                                         # duplicate task id
        lambda s: replace(s, projects=s.projects + (Project("d370knsv", "Twin", "Why", "research"),)),  # a project with a task's id
        lambda s: replace(s, groups=(Group("d370knsv", "fx", "Twin"),)),                 # a group with a task's id
        lambda s: replace(s, groups=(Group("hnc9x8q1", "nope", "Lost"),)),               # unknown parent of a group
        lambda s: replace(s, projects=s.projects + (Project("tk", "Talk", "Why", "service", parent="nope"),)),  # unknown parent of a project
        lambda s: replace(s, tasks=(task(owner="agents"),)),                             # unknown owner
        lambda s: replace(s, tasks=(task(usage=(Usage("agents", 1),)),)),                # usage of an unknown resource
        lambda s: replace(s, tasks=(task(usage=(Usage("human", 1),)),)),                   # usage of a renewable resource
        lambda s: replace(s, tasks=(task(owner="claude"),)),                             # owner is a budget
        lambda s: replace(s, tasks=(task(dependencies=(Dependency("qm4gpp99"),)),)),         # unknown predecessor
        lambda s: replace(s, tasks=(task(parent="qm4gpp99"),)),                         # unknown parent
        lambda s: replace(s, tasks=(task(id="d370knsv"), task(id="hnc9x8q1", parent="d370knsv"))),  # a task as a parent
        lambda s: replace(s, tasks=(task(id="d370knsv"),),
                          groups=(Group("hnc9x8q1", "d370knsv", "Under a task"),)),       # a group under a task
        lambda s: replace(s, tasks=(task(),), groups=(Group("hnc9x8q1", "j8x8j1cf", "A"),
                                                      Group("j8x8j1cf", "hnc9x8q1", "B"))),  # group loop
        lambda s: replace(s, availabilities=(Availability("agents", "UTC", WEEKDAYS),)),  # unknown resource
        lambda s: replace(s, availabilities=s.availabilities * 2),                        # two availabilities
    ],
)
def test_state_rules_reject(broken: object) -> None:
    valid = state(task())
    with pytest.raises(DomainError):
        broken(valid)  # type: ignore[operator]


def test_a_task_takes_the_nearest_project_up_its_parent_links() -> None:
    s = state(task())
    nested = replace(
        s,
        projects=s.projects + (Project("tk", "Talk", "Why", "service", parent="fx"),),
        tasks=(task(id="wv0fmx0q", parent="d370knsv"),), groups=(Group("d370knsv", "tk", "Talk work"),),
    )
    assert nested.project_of == {"d370knsv": "tk", "wv0fmx0q": "tk"}
    assert nested.above["wv0fmx0q"] == {"d370knsv", "tk", "fx"}


def test_a_parent_cycle_through_groups_and_projects_fails_naming_its_nodes() -> None:
    s = state(task())
    with pytest.raises(DomainError, match=r"^parent cycle: d370knsv -> tk -> d370knsv$"):
        replace(s, projects=s.projects + (Project("tk", "Talk", "Why", "service", parent="d370knsv"),),
                tasks=(task(id="wv0fmx0q", parent="d370knsv"),), groups=(Group("d370knsv", "tk", "Talk work"),))


def test_a_node_whose_parent_is_a_task_fails_naming_both() -> None:
    with pytest.raises(DomainError, match=r"^hnc9x8q1: its parent d370knsv is a task, and a task has no children"):
        state(task(id="d370knsv"), task(id="hnc9x8q1", parent="d370knsv"))


def test_ids_are_unique_across_projects_groups_and_tasks() -> None:
    with pytest.raises(DomainError, match=r"^duplicate node id 'd370knsv'$"):
        state(task(id="d370knsv"), groups=(Group("d370knsv", "fx", "Twin"),))


def test_usage_of_a_budget_is_accepted() -> None:
    s = state(task(usage=(Usage("claude", 3.5),)))
    assert s.tasks[0].usage == (Usage("claude", 3.5),)


def test_a_group_cannot_be_its_own_parent() -> None:
    with pytest.raises(DomainError, match="group hnc9x8q1 cannot be its own parent"):
        Group("hnc9x8q1", "hnc9x8q1", "Loop")
    with pytest.raises(DomainError):
        Group("Hnc", "fx", "Bad id")


# ----- registries -----

def test_a_project_naming_an_unregistered_category_is_rejected() -> None:
    with pytest.raises(DomainError, match="project fx: category 'research' is not registered"):
        State(projects=(Project("fx", "Paper", "Why", "research"),), tasks=(), resources=(),
              categories=(), task_types=TASK_TYPES)


def test_a_task_naming_an_unregistered_type_is_rejected() -> None:
    with pytest.raises(DomainError, match="d370knsv: task type 'code' is not registered"):
        State(projects=(Project("fx", "Paper", "Why", "research"),), tasks=(task(),),
              resources=(Resource("human", "Alex", ResourceKind.RENEWABLE, "hours", 1),),
              categories=CATEGORIES, task_types=())


def test_a_category_registered_twice_in_one_state_is_rejected() -> None:
    from cranepm.domain.model import Category
    with pytest.raises(DomainError, match="duplicate category 'research'"):
        State(projects=(), tasks=(), resources=(), categories=(Category("research"), Category("research")))


def test_a_negative_weekly_target_is_rejected() -> None:
    from cranepm.domain.model import Category
    with pytest.raises(DomainError, match="weekly target"):
        Category("research", weekly_target_hours=-1)
