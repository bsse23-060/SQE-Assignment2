"""Mathematical checks; these are never logged as website results."""

import pytest

from edenrobe_qa.statistics import clopper_pearson_lower, summarize, use_case_decision


@pytest.mark.parametrize("passes,failures", [(29, 0), (45, 1), (59, 2)])
def test_assignment_acceptance_thresholds(passes, failures):
    assert clopper_pearson_lower(passes, failures) >= 0.90
    assert summarize(passes, failures).decision == "ACCEPTED"


@pytest.mark.parametrize("passes,failures", [(28, 0), (44, 1), (58, 2)])
def test_one_fewer_execution_does_not_establish_goal(passes, failures):
    assert clopper_pearson_lower(passes, failures) < 0.90
    assert summarize(passes, failures).decision != "ACCEPTED"


def test_zero_failure_closed_form_is_one_sided():
    assert clopper_pearson_lower(29, 0) == pytest.approx(0.05 ** (1 / 29))
    assert clopper_pearson_lower(29, 0) == pytest.approx(0.9018553723227043)


def test_no_completed_observations_are_inconclusive():
    result = summarize(0, 0, 290)
    assert result.completed == 0
    assert result.observed_pass_rate is None
    assert result.lower_bound_95 == 0
    assert result.decision == "INCONCLUSIVE"


def test_blockers_never_inflate_sample_or_rate():
    result = summarize(28, 1, 100)
    assert result.completed == 29
    assert result.observed_pass_rate == pytest.approx(28 / 29)
    assert result.decision == "NOT ACCEPTED"
    assert result.lower_bound_95 == clopper_pearson_lower(28, 1)


def test_no_passes_have_zero_bound():
    assert clopper_pearson_lower(0, 29) == 0
    assert summarize(0, 29).decision == "NOT ACCEPTED"


@pytest.mark.parametrize("passes,failures", [(-1, 0), (1, -1), (1.2, 0), (True, 0)])
def test_invalid_counts_are_rejected(passes, failures):
    with pytest.raises(ValueError):
        clopper_pearson_lower(passes, failures)


@pytest.mark.parametrize("confidence", [0, 1, -0.5, float("nan"), True])
def test_invalid_confidence_is_rejected(confidence):
    with pytest.raises(ValueError):
        clopper_pearson_lower(29, 0, confidence)


def test_use_case_requires_both_main_tests():
    assert use_case_decision("ACCEPTED", "ACCEPTED") == "ACCEPTED"
    assert use_case_decision("ACCEPTED", "INCONCLUSIVE") == "INCONCLUSIVE"
    assert use_case_decision("ACCEPTED", "NOT ACCEPTED") == "NOT ACCEPTED"


def test_adding_success_increases_bound_and_failure_decreases_it():
    baseline = clopper_pearson_lower(29, 1)
    assert clopper_pearson_lower(30, 1) > baseline
    assert clopper_pearson_lower(29, 2) < baseline
