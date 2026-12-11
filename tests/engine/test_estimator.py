"""The estimator (cranepm/engine/estimator.py): on histories of done tasks, each class's observed ratio of effort to
estimated hours, its effective count and its credibility-weighted ratio, a new task's suggested estimate, and a
backtest, against values worked out by hand. NOW is the data date; a task finished at NOW weighs 1.

HISTORY, every task finished at NOW: five coding tasks on the agents, estimated 4, 2, 2, 4 and 8 h, took 1, 1, 0.5, 2
and 3.5 h: 20 h estimated, 8 h of effort, observed 0.4, effective count 5; their own ratios 0.25, 0.5, 0.25, 0.5 and
0.4375, whose median is 0.4375. Beside them, three coding tasks on the agents that do not count: a lone record
(effort 0), one no record was read for (effort None), one estimated at no hours. One documentation task on the agents,
estimated 2 h, took 2 h: observed 1, from one task. One papers task of the human's, estimated 6 h, no record read. The
agents across their types and the whole plan: 22 h estimated, 10 h of effort, 6 counted, observed 10/22; their own
ratios 0.25, 0.25, 0.4375, 0.5, 0.5 and 1, median 0.46875. Three coding tasks on the agents were landed, their
landings 0.25, 0.5 and 1 h: the first and last counted ones, and the lone record, which lands though its effort counts
toward no ratio; median 0.5 h.

Credibility, k = 5, each ratio z x observed + (1 - z) x its parent's, z = n / (n + 5):
- the plan: 6/11 x 10/22 + 5/11 x 1 = 170/242;
- the agents: 6/11 x 10/22 + 5/11 x 170/242 = 1510/2662; the human counts none, so takes the plan's, 170/242;
- coding on the agents: 5/10 x 0.4 + 5/10 x 1510/2662 = 0.4836; documentation: 1/6 x 1 + 5/6 x 1510/2662 = 0.6394;
  papers on the human: the human's, 170/242.

EVEN, the credibility history: five coding tasks on the agents at NOW, each 2 h estimated and 1 h of effort, observed
0.5, effective 5, so z = 1/2 at each level: the plan 0.75, the agents 0.625, coding 0.5625. A new coding task of 8 h:
4.5 h; documentation on the agents, no history, takes the agents': 5 h; papers on the human, no history on the human,
takes the plan's, 6 h to 4.5 h; and a plan of no history suggests 6 h unchanged.

RECENT, the half-life history, a half-life of 7 days: a coding task finished at NOW, 2 h estimated, 1 h of effort; one
finished 7 days before, 4 h estimated, 10 h of effort, weighing 1/2; one finished a day after NOW, not done as of NOW.
Effective count 1.5; observed (1 x 1 + 1/2 x 10) / (1 x 2 + 1/2 x 4) = 1.5, where equal weights would give 11/6. With
k = 1.5, z = 1/2 at each level: the plan 1.25, the agents 1.375, coding 1.4375; a count of 2 in place of 1.5 would
give z = 4/7.

Each rule has its control: a resource of no counted task takes the plan's ratio, a type of none its resource's; a
ratio that would round a task to no slot gives one slot; a landing's time never moves a ratio or a suggestion's
hours; a backtest's ratios rest only on the tasks finished by its cut-off."""

from datetime import datetime, timedelta, timezone

import pytest

from cranepm.engine.estimator import (CREDIBILITY_TASKS, HALF_LIFE_DAYS, NO_CORRECTION, Actual, Basis, Ratio,
                                      backtest, calibrate, on_the_grid)

NOW = datetime(2026, 12, 10, tzinfo=timezone.utc)
CODING = [Actual("coding", "agents", NOW, h, e, landed)
          for h, e, landed in ((4, 1, 0.25), (2, 1, None), (2, 0.5, None), (4, 2, None), (8, 3.5, 0.5))]
NOT_COUNTED = [Actual("coding", "agents", NOW, 3, 0, 1), Actual("coding", "agents", NOW, 3, None),
               Actual("coding", "agents", NOW, 0, 1)]
HISTORY = [*CODING, *NOT_COUNTED, Actual("documentation", "agents", NOW, 2, 2), Actual("papers", "human", NOW, 6, None)]
EVEN = [Actual("coding", "agents", NOW, 2, 1) for _ in range(5)]
WEEK = 7.0
RECENT = [Actual("coding", "agents", NOW, 2, 1), Actual("coding", "agents", NOW - timedelta(days=WEEK), 4, 10),
          Actual("coding", "agents", NOW + timedelta(days=1), 2, 8)]


def test_each_class_has_its_hand_worked_counts_observed_ratio_and_median() -> None:
    assert (HALF_LIFE_DAYS, CREDIBILITY_TASKS) == (28, 5)  # the hand-worked ratios take k = 5
    found = calibrate(HISTORY, NOW)
    assert found.by_type == {
        ("coding", "agents"): Ratio(8, 5, 5, 20, 8, 0.4, pytest.approx(0.2 + 0.5 * 1510 / 2662), 0.4375, 3, 0.5),
        ("documentation", "agents"): Ratio(1, 1, 1, 2, 2, 1, pytest.approx(1 / 6 + 5 / 6 * 1510 / 2662), 1),
        ("papers", "human"): Ratio(1, 0, 0, 0, 0, None, pytest.approx(170 / 242), None)}
    assert found.by_resource == {
        "agents": Ratio(9, 6, 6, 22, 10, pytest.approx(10 / 22), pytest.approx(1510 / 2662), 0.46875, 3, 0.5),
        "human": Ratio(1, 0, 0, 0, 0, None, pytest.approx(170 / 242), None)}
    assert found.plan == Ratio(10, 6, 6, 22, 10, pytest.approx(10 / 22), pytest.approx(170 / 242), 0.46875, 3, 0.5)


def test_a_task_s_weight_halves_every_half_life_and_a_task_finished_after_the_data_date_is_not_done() -> None:
    found = calibrate(RECENT, NOW, half_life_days=WEEK, credibility_tasks=1.5)
    coding = found.by_type[("coding", "agents")]
    assert (coding.done, coding.counted, coding.effective, coding.observed) == (2, 2, 1.5, 1.5)
    assert (found.plan.ratio, found.by_resource["agents"].ratio, coding.ratio) == (1.25, 1.375, 1.4375)
    assert calibrate(RECENT, NOW + timedelta(days=1), half_life_days=WEEK).plan.done == 3


def test_a_class_s_ratio_moves_from_its_parent_s_toward_its_observed_one_as_its_effective_count_grows() -> None:
    found = calibrate(EVEN, NOW)
    assert (found.plan.ratio, found.by_resource["agents"].ratio) == (0.75, 0.625)
    assert found.by_type[("coding", "agents")].ratio == 0.5625
    assert found.suggest("coding", "agents", 8)[:2] == (4.5, Basis("coding", "agents", found.by_type[("coding", "agents")]))
    assert calibrate(EVEN, NOW, credibility_tasks=0.001).by_type[("coding", "agents")].ratio == pytest.approx(0.5, 1e-3)


def test_a_class_of_no_history_takes_its_parent_s_ratio_down_to_no_correction() -> None:
    found = calibrate(EVEN, NOW)
    assert found.suggest("documentation", "agents", 8)[:2] == (5, Basis(None, "agents", found.by_resource["agents"]))
    assert found.suggest("papers", "human", 6)[:2] == (4.5, Basis(None, None, found.plan))
    nothing = calibrate([], NOW)
    assert nothing.plan.ratio == NO_CORRECTION
    assert nothing.suggest("papers", "human", 6)[:2] == (6, Basis(None, None, nothing.plan))
    assert calibrate(HISTORY, NOW).suggest("papers", "human", 6)[0] == on_the_grid(6 * 170 / 242)  # human counts none


def test_a_suggestion_falls_on_the_slot_grid_and_holds_at_least_one_slot() -> None:
    found = calibrate(HISTORY, NOW)
    assert found.suggest("coding", "agents", 3)[0] == 1.5  # 1.45 h, nearest 1.5
    assert found.suggest("coding", "agents", 0.25)[0] == 0.25  # 0.12 h, which rounds to no slot
    assert found.suggest("coding", "agents", 0)[0] == 0  # a milestone stays one
    assert on_the_grid(0.125) == 0.25
    assert on_the_grid(0.375) == 0.5


def test_a_landing_s_time_moves_no_ratio_and_is_named_from_the_nearest_class_with_one() -> None:
    unlanded = calibrate([Actual(a.type, a.resource, a.finished, a.hours, a.effort_hours) for a in HISTORY], NOW)
    found = calibrate(HISTORY, NOW)
    assert unlanded.by_type[("coding", "agents")].ratio == found.by_type[("coding", "agents")].ratio
    assert unlanded.suggest("coding", "agents", 6)[0] == found.suggest("coding", "agents", 6)[0] == 3  # 6 x 0.4836
    assert found.suggest("coding", "agents", 6)[2] == Basis("coding", "agents", found.by_type[("coding", "agents")])
    assert found.suggest("documentation", "agents", 6)[2] == Basis(None, "agents", found.by_resource["agents"])
    assert found.suggest("papers", "human", 6)[2] == Basis(None, None, found.plan)
    assert unlanded.suggest("coding", "agents", 6)[2] is None


def test_a_backtest_takes_its_ratios_from_the_tasks_finished_by_its_cut_off_and_suggests_those_after_it() -> None:
    """EVEN trains it; after the cut-off, coding on the agents: 8 h estimated, 4 h of effort, suggested 4.5 h; 4 h
    estimated, 3 h of effort, suggested 2.25 h; and one no record was read for, which is not tested. 12 h estimated,
    6.75 h suggested, 7 h of effort: the estimates off by 5/7, the suggestions by 0.25/7. Each task's factor off: its
    estimates 2 and 4/3, its suggestions 4.5/4 and 3/2.25; the median of two factors is their geometric mean."""
    after = [Actual("coding", "agents", NOW + timedelta(days=1), 8, 4), Actual("coding", "agents", NOW + timedelta(days=2), 4, 3),
             Actual("coding", "agents", NOW + timedelta(days=3), 4, None)]
    found = backtest([*EVEN, *after], NOW)
    assert (found.trained, found.tested, found.estimated, found.suggested, found.effort_hours) == (5, 2, 12, 6.75, 7)
    assert (found.estimated_error, found.suggested_error) == (pytest.approx(5 / 7), pytest.approx(0.25 / 7))
    assert found.estimated_factor == pytest.approx((2 * 4 / 3) ** 0.5)
    assert found.suggested_factor == pytest.approx((4.5 / 4 * 3 / 2.25) ** 0.5)
    assert backtest(EVEN, NOW).tested == 0 and backtest(EVEN, NOW).suggested_error is None
