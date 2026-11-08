"""Exact fixed-sample binomial calculations for the assignment's QA goal.

PASS means the expected behavior occurred, including correct rejection in a
negative test. BLOCKED is not a binomial observation and must never be a pass.
"""

from dataclasses import asdict, dataclass
from numbers import Integral

from scipy.stats import beta


@dataclass(frozen=True)
class StatisticalResult:
    completed: int
    passes: int
    failures: int
    blocked: int
    observed_pass_rate: float | None
    lower_bound_95: float
    decision: str

    def to_dict(self) -> dict:
        return asdict(self)


def _count(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral) or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer")
    return int(value)


def clopper_pearson_lower(
    passes: int, failures: int, confidence: float = 0.95
) -> float:
    """One-sided exact lower confidence bound, with zero when passes == 0.

    This is NOT the lower end of a two-sided 95% interval. The one-sided alpha
    here is 0.05, as the assignment explicitly requires.
    """
    passes = _count("passes", passes)
    failures = _count("failures", failures)
    if isinstance(confidence, bool) or not 0 < confidence < 1:
        raise ValueError("confidence must lie strictly between zero and one")
    if passes == 0:
        return 0.0
    return float(beta.ppf(1 - confidence, passes, failures + 1))


def summarize(
    passes: int,
    failures: int,
    blocked: int = 0,
    target: float = 0.90,
    confidence: float = 0.95,
) -> StatisticalResult:
    """Assess completed observations; unattempted fixture rows are never inputs.

    INCONCLUSIVE denotes less than the minimum all-pass sample size. At or above
    that size a bound below target is NOT ACCEPTED, which is failure to establish
    the goal, not proof that the underlying success probability is below 90%.
    """
    passes = _count("passes", passes)
    failures = _count("failures", failures)
    blocked = _count("blocked", blocked)
    if isinstance(target, bool) or not 0 < target < 1:
        raise ValueError("target must lie strictly between zero and one")
    lower = clopper_pearson_lower(passes, failures, confidence)
    completed = passes + failures
    # Derive the minimum rather than embedding the assignment's 29 constant.
    from math import ceil, log

    minimum = ceil(log(1 - confidence) / log(target))
    if lower >= target:
        decision = "ACCEPTED"
    elif completed < minimum:
        decision = "INCONCLUSIVE"
    else:
        decision = "NOT ACCEPTED"
    return StatisticalResult(
        completed=completed,
        passes=passes,
        failures=failures,
        blocked=blocked,
        observed_pass_rate=(passes / completed if completed else None),
        lower_bound_95=lower,
        decision=decision,
    )


def use_case_decision(valid_decision: str, invalid_decision: str) -> str:
    allowed = {"ACCEPTED", "NOT ACCEPTED", "INCONCLUSIVE"}
    if valid_decision not in allowed or invalid_decision not in allowed:
        raise ValueError("Unknown test-case decision")
    if valid_decision == invalid_decision == "ACCEPTED":
        return "ACCEPTED"
    if "NOT ACCEPTED" in (valid_decision, invalid_decision):
        return "NOT ACCEPTED"
    return "INCONCLUSIVE"
