"""The objective's weekly-target parts: the week, the human's done
hours in it, counted in quarter slots (four to a slot, so the attended share stays whole), and their
share among categories when they exceed the working hours there; and the translation's breaks."""

from datetime import timezone

from cranepm.domain.model import (
    Availability, Category, Dependency, Project, State, Status, Task, TimeRange,
)
from cranepm.engine.critical_path import _Run
from cranepm.engine.objective import done_slots, share, week_of, weekly_shortfall
from cranepm.engine.slots import ResourceSlots, slot_floor
from cranepm.engine.translation import Translation, breaks, longest_spans
from registries import TASK_TYPES
from state_builder import AGENTS, AROUND_THE_CLOCK, EVERY_DAY, HUMAN, NY, WEEKDAYS, ZONES, task, utc

THE_HUMAN = Availability("human", NY.key, WEEKDAYS)


def started(ident: str, hours: float, remaining: float, since: str) -> Task:
    return task(ident, hours, status=Status.IN_PROGRESS, remaining_hours=remaining, actual_start=utc(since))


def translation(*tasks: Task, data_date: str, the_human: Availability = THE_HUMAN) -> Translation:
    projects = (Project("a", "A", "Goal.", "research"), Project("b", "B", "Goal.", "service"))
    resources = (HUMAN, AGENTS)
    state = State(projects, tasks, resources, (the_human, Availability("agents", NY.key, WEEKDAYS)),
                  categories=(Category("research", weekly_target_hours=8), Category("service", weekly_target_hours=8)),
                  task_types=TASK_TYPES)
    return Translation(_Run(state, utc(data_date), ZONES, "human"))


# ----- the week -----

def test_the_week_runs_monday_to_monday_in_the_humans_zone_across_a_change_of_clocks() -> None:
    # Clocks go back on Sunday 2026-11-01: the week opens at 04:00Z (EDT) and closes at 05:00Z (EST).
    assert week_of(slot_floor(utc("2026-10-28T15:00")), NY) == (slot_floor(utc("2026-10-26T04:00")),
                                                               slot_floor(utc("2026-11-02T05:00")))


def test_plant_the_week_in_utc_opens_at_midnight_utc() -> None:
    assert week_of(slot_floor(utc("2026-10-28T15:00")), timezone.utc)[0] == slot_floor(utc("2026-10-26T00:00"))


def test_the_week_is_read_on_the_date_in_the_zone_given() -> None:
    # Monday 02:00Z is Sunday evening in New York: in UTC its week opens that Monday, in New York a week earlier.
    monday = slot_floor(utc("2026-10-26T02:00"))
    assert (week_of(monday, timezone.utc)[0], week_of(monday, NY)[0]) == (slot_floor(utc("2026-10-26T00:00")),
                                                                         slot_floor(utc("2026-10-19T04:00")))


# ----- done hours: laid back from the data date, counted once -----

def test_done_hours_are_laid_back_from_the_data_date_so_the_latest_count_in_the_week() -> None:
    # 12 h done since Friday 09:00, data date Tuesday 09:00: Monday's 8 h and Friday's last 4 h; 8 h in the week.
    tr = translation(started("a-1", 16, 4, "2026-11-13T14:00"), data_date="2026-11-17T14:00")
    assert done_slots(tr, week_of(tr.dd, NY)[0]) == {"research": 128}


def test_control_done_hours_laid_forward_from_the_actual_start_would_count_four_hours() -> None:
    # The rule's alternative: forward from Friday 09:00 the 12 h fill Friday and Monday morning, 4 h in the week.
    tr = translation(started("a-1", 16, 4, "2026-11-13T14:00"), data_date="2026-11-17T14:00")
    assert done_slots(tr, week_of(tr.dd, NY)[0]) != {"research": 64}


def test_done_hours_never_exceed_the_working_hours_from_the_actual_start() -> None:
    # 12 h done, but only Monday's 8 working hours lie between the actual start and the data date.
    tr = translation(started("a-1", 16, 4, "2026-11-16T14:00"), data_date="2026-11-17T14:00")
    assert done_slots(tr, week_of(tr.dd, NY)[0]) == {"research": 128}


def test_done_hours_beyond_the_working_hours_in_the_week_are_shared_among_categories() -> None:
    # a-1 claims Monday's 8 h (128 quarter slots) and b-1 2.5 h (40); the user worked 128 there, shared 128:40 by
    # the largest remainder: 97.52 research and 30.48 service give 97 and 30, and the one left goes to research.
    tr = translation(started("a-1", 16, 8, "2026-11-16T14:00"), started("b-1", 16, 13.5, "2026-11-16T14:00"),
                     data_date="2026-11-17T14:00")
    assert done_slots(tr, week_of(tr.dd, NY)[0]) == {"research": 98, "service": 30}


def test_attended_agent_work_counts_its_attended_share_of_its_done_hours() -> None:
    # 8 h of attended agent work done on Monday, where agents and the user both work, at the default half share.
    attended = Task("a-1", "a", "a-1", "Why.", "Done.", "code", Status.DONE, "agents", hours=8, attended=True,
                    actual_start=utc("2026-11-16T14:00"), actual_finish=utc("2026-11-16T22:00"))
    tr = translation(attended, data_date="2026-11-17T14:00")
    assert done_slots(tr, week_of(tr.dd, NY)[0]) == {"research": 64}


def test_plant_agent_work_not_attended_counts_nothing() -> None:
    unattended = Task("a-1", "a", "a-1", "Why.", "Done.", "code", Status.DONE, "agents", hours=8,
                      actual_start=utc("2026-11-16T14:00"), actual_finish=utc("2026-11-16T22:00"))
    tr = translation(unattended, data_date="2026-11-17T14:00")
    assert done_slots(tr, week_of(tr.dd, NY)[0]) == {}


def done(ident: str, hours: float, start: str, finish: str) -> Task:
    return Task(ident, ident.split("-")[0], ident, "Why.", "Done.", "code", Status.DONE, "human", hours=hours,
                actual_start=utc(start), actual_finish=utc(finish))


def test_done_hours_lay_back_from_the_actual_finish_so_work_done_before_the_week_counts_nothing() -> None:
    # a-1 was done last Thursday; laid back from the data date it would fill Monday instead.
    tr = translation(done("a-1", 8, "2026-11-12T14:00", "2026-11-12T22:00"), data_date="2026-11-17T14:00")
    assert done_slots(tr, week_of(tr.dd, NY)[0]) == {}


def test_done_hours_of_every_task_in_a_category_add_up_past_one_done_before_the_week() -> None:
    tr = translation(done("a-1", 8, "2026-11-12T14:00", "2026-11-12T22:00"),
                     done("a-2", 2, "2026-11-16T14:00", "2026-11-16T16:00"),
                     done("a-3", 3, "2026-11-16T16:00", "2026-11-16T19:00"), data_date="2026-11-17T14:00")
    assert done_slots(tr, week_of(tr.dd, NY)[0]) == {"research": 5 * 16}


def test_a_done_milestone_and_a_cancelled_task_with_an_actual_start_count_nothing() -> None:
    cancelled = Task("a-2", "a", "a-2", "Why.", "Done.", "code", Status.CANCELLED, "human", hours=4,
                     actual_start=utc("2026-11-16T14:00"))
    tr = translation(done("a-1", 0, "2026-11-16T15:00", "2026-11-16T15:00"), cancelled, data_date="2026-11-17T14:00")
    assert done_slots(tr, week_of(tr.dd, NY)[0]) == {}


def test_only_open_tasks_with_work_place_hours_in_the_week() -> None:
    # A milestone of the user's places no hour, so the shortfall term models none for it; the user's two-hour task does.
    milestone = Task("a-1", "a", "a-1", "Why.", "Done.", "code", Status.NOT_STARTED, "human", hours=0)
    tr = translation(milestone, Task("a-2", "a", "a-2", "Why.", "Done.", "code", Status.NOT_STARTED, "human", hours=2),
                     data_date="2026-11-16T14:00")
    weekly_shortfall(tr, NY)
    assert [v.name for v in tr.model.proto.variables if v.name.startswith("week start")] == ["week start a-2"]


def test_the_slot_at_the_weeks_opening_counts() -> None:
    # The user works around the clock here: 4 h done from Sunday 22:00 to Monday 02:00 New York, 2 h in the week.
    always = Availability("human", NY.key, AROUND_THE_CLOCK, holidays=None)
    tr = translation(done("a-1", 4, "2026-11-16T03:00", "2026-11-16T07:00"), data_date="2026-11-16T15:00", the_human=always)
    assert done_slots(tr, week_of(tr.dd, NY)[0]) == {"research": 8 * 4}


def test_a_range_to_24_00_on_sunday_puts_the_weeks_last_slot_in_the_week() -> None:
    # Sunday 22 November 23:00 New York, 04:00Z on Monday: the week's last four slots, 23:00 to 24:00, are the user's.
    to_the_end = Availability("human", NY.key, tuple((TimeRange.from_text("00:00", "24:00"),) for _ in range(7)),
                              holidays=None)
    tr = translation(Task("a-1", "a", "a-1", "Why.", "Done.", "code", Status.NOT_STARTED, "human", hours=2),
                     data_date="2026-11-23T04:00", the_human=to_the_end)
    weekly_shortfall(tr, NY)
    assert {v.name: list(v.domain) for v in tr.model.proto.variables if v.name.startswith("week slots")} == {
        "week slots before a-1": [0, 4], "week slots through a-1": [0, 4]}


def test_share_gives_the_slot_left_to_the_largest_remainder_not_the_first_name() -> None:
    # a: 2 x 2 / 3 = 1 rem 1; b: 1 x 2 / 3 = 0 rem 2, so b takes the slot left.
    assert share({"a": 2, "b": 1}, 2) == {"a": 1, "b": 1}


def test_share_by_largest_remainder_ties_to_the_first_name() -> None:
    assert share({"research": 30, "service": 10}, 20) == {"research": 15, "service": 5}
    assert share({"c": 1, "a": 1, "b": 1}, 2) == {"a": 1, "b": 1, "c": 0}
    assert share({"a": 3, "b": 1}, 8) == {"a": 3, "b": 1}


def test_plant_a_share_that_scales_down_counts_less_than_the_room() -> None:
    # Control for the rule: plain floors would leave a slot unshared.
    counted, room = {"c": 1, "a": 1, "b": 1}, 2
    assert sum(n * room // 3 for n in counted.values()) < sum(share(counted, room).values()) == room


# ----- breaks -----

def test_breaks_are_the_runs_of_slots_the_resource_does_not_work() -> None:
    slots = ResourceSlots(THE_HUMAN, NY)
    dd = slot_floor(utc("2026-11-20T14:00"))  # Friday 09:00 New York
    # Friday works 32 slots; the weekend and Monday morning, to 14:00Z, are one break of 64 + 192 slots.
    assert breaks(slots, dd, 4 * 24 * 4)[:2] == [(32, 32 + 256), (32 + 256 + 32, 32 + 256 + 32 + 64)]


def test_plant_breaks_of_a_resource_working_every_hour_are_empty() -> None:
    always = Availability("human", NY.key, AROUND_THE_CLOCK, holidays=None)
    assert breaks(ResourceSlots(always, NY), slot_floor(utc("2026-11-20T14:00")), 40) == []


def _longest_by_trying_every_start(slots: ResourceSlots, work: int, start: int, end: int) -> int:
    return max(slots.advance(slots.first_at_or_after(t), work) - t for t in range(start, end + 1))


def test_the_longest_span_is_the_longest_from_any_start_in_the_window() -> None:
    # The user's weekdays, 09:00 to 17:00 New York, over Thursday 26 November (Thanksgiving) to the next Tuesday: a start
    # on Wednesday evening waits out the holiday and the weekend. Checked against trying every start in the window.
    slots = ResourceSlots(THE_HUMAN, NY)
    start, end = slot_floor(utc("2026-11-25T14:00")), slot_floor(utc("2026-12-01T18:00"))
    for works in ([1], [4], [33], [1, 32, 100]):
        assert longest_spans(slots, works, start, end) == sum(
            _longest_by_trying_every_start(slots, n, start, end) for n in works), works
    # A window with no working slot: the span from its start alone.
    saturday = slot_floor(utc("2026-11-28T14:00"))
    assert longest_spans(slots, [4], saturday, saturday + 8) == _longest_by_trying_every_start(slots, 4, saturday, saturday + 8)


def test_the_proven_horizon_adds_every_task_and_lag_between_modelled_tasks_at_its_longest_span() -> None:
    # The user works every day and the agents on weekdays. a-1 is done; a-2, the user's four hours, follows it after two hours,
    # a lag from a done task that the earliest start already holds; a-3, the agents' two hours, follows a-2 after one
    # hour on the agents' slots. The bound: the latest earliest start, plus a-2's and a-3's work and a-3's lag, each
    # at its longest span over the window the bound reaches, found here by trying every start.
    every_day = Availability("human", NY.key, EVERY_DAY)
    a2 = Task("a-2", "a", "a-2", "Why.", "Done.", "code", Status.NOT_STARTED, "human", hours=4,
              dependencies=(Dependency("a-1", 2),))
    a3 = Task("a-3", "a", "a-3", "Why.", "Done.", "code", Status.NOT_STARTED, "agents", hours=2,
              dependencies=(Dependency("a-2", 1),))
    base = translation(done("a-1", 2, "2026-11-13T14:00", "2026-11-13T16:00"), a2, a3, data_date="2026-11-20T14:00",
                       the_human=every_day)
    the_human, agents = base.run.task_slots["a-2"], base.run.task_slots["a-3"]
    fixed = base.dd + max(base.earliest.values())
    end = max(f for placement in (base.serial, base.starting) for _, f in placement.values())
    while (bound := fixed + sum(_longest_by_trying_every_start(slots, n, base.dd, end)
                                for slots, n in ((the_human, 16), (agents, 8), (agents, 4)))) > end:
        end = bound
    assert base.proven_horizon() == end - base.dd
    assert base.proven_horizon() > base.horizon  # this network's placements and a day cut the window short
