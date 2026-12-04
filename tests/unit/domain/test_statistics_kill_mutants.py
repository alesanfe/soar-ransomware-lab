#!/usr/bin/env python3
"""Mutation-kill tests for domain statistics — all 44 documented survivors
live in the incomplete-beta / Student-t machinery (``betacf`` 16, ``betai``
23, ``t_cdf`` 5), reachable only through ``t_critical_975``/``welch_ci95``.
Exact textbook t-quantiles kill arithmetic, sign and branch mutants inside
the continued fraction."""


import pytest

from soar_lab.domain.statistics import (
    MetricNotComputable,
    _betai,
    _t_cdf,
    t_critical_975,
    welch_ci95,
)

# Textbook two-sided 97.5% critical values (scipy t.ppf(0.975, df)).
T_CRIT = {
    1: 12.7062047364,
    2: 4.3026527297,
    3: 3.1824463053,
    4: 2.7764451052,
    5: 2.5705818356,
    10: 2.2281388520,
    20: 2.0859634473,
    30: 2.0422724563,
    60: 2.0002978220,
    120: 1.9799304051,
    1000: 1.9623390811,
}


class TestTCriticalExactValues:
    """Each row pins the continued-fraction output — any arithmetic flip
    in betacf/betai destroys convergence to these values."""

    @pytest.mark.parametrize("df,expected", sorted(T_CRIT.items()))
    def test_critical_value_matches_textbook(self, df, expected):
        assert t_critical_975(float(df)) == pytest.approx(expected, rel=1e-9)

    def test_monotone_decreasing_in_df(self):
        vals = [t_critical_975(df) for df in (1, 2, 5, 10, 30, 100)]
        assert vals == sorted(vals, reverse=True)

    def test_normal_limit_at_large_df(self):
        assert t_critical_975(1e6) == pytest.approx(1.959963984540054, rel=1e-12)
        assert t_critical_975(1e12) == pytest.approx(1.959963984540054, rel=1e-12)

    def test_just_below_limit_uses_bisection(self):
        """df=999999 must NOT take the constant-return branch."""
        assert t_critical_975(999_999.0) == pytest.approx(1.95996, abs=1e-4)

    @pytest.mark.parametrize("df", [0, -1, -0.5, float("nan"), float("inf"), float("-inf")])
    def test_invalid_df_raises(self, df):
        with pytest.raises(MetricNotComputable):
            t_critical_975(df)


class TestTCdfAndBetaInternals:
    """Direct hits on _t_cdf/_betai branch mutants."""

    def test_t_cdf_symmetry(self):
        """CDF(0)=0.5; symmetric around it — kills the t>=0 branch flip."""
        assert _t_cdf(0.0, 10) == pytest.approx(0.5)
        pos = _t_cdf(1.5, 10)
        neg = _t_cdf(-1.5, 10)
        assert pos + neg == pytest.approx(1.0)
        assert pos > 0.5 > neg

    def test_t_cdf_known_values(self):
        # scipy: t.cdf(1.0, df=10) = 0.8295534; t.cdf(2.0, df=4) = 0.9419422
        assert _t_cdf(1.0, 10) == pytest.approx(0.8295534338, rel=1e-7)
        assert _t_cdf(2.0, 4) == pytest.approx(0.9419416979, rel=1e-7)

    def test_betai_boundaries(self):
        """x<=0 → 0, x>=1 → 1 — kills the boundary flips and early returns."""
        assert _betai(2.0, 3.0, 0.0) == 0.0
        assert _betai(2.0, 3.0, -0.5) == 0.0
        assert _betai(2.0, 3.0, 1.0) == 1.0
        assert _betai(2.0, 3.0, 1.5) == 1.0

    def test_betai_known_value(self):
        """I_x(a,b) below/above the continued-fraction branch threshold.
        betainc(2,3,x) = 6x² - 8x³ + 3x⁴ → x=0.3 → 0.3483, x=0.8 → 0.9728."""
        # x=0.3 < (a+1)/(a+b+2)=0.428… → direct branch (bt*betacf/a)
        assert _betai(2.0, 3.0, 0.3) == pytest.approx(0.3483, rel=1e-7)
        # x=0.8 > threshold → complement branch (1 - bt*betacf(b,a,1-x)/b)
        assert _betai(2.0, 3.0, 0.8) == pytest.approx(0.9728, rel=1e-7)

    def test_betai_monotone_in_x(self):
        xs = [0.1, 0.25, 0.5, 0.75, 0.9]
        vals = [_betai(1.5, 2.5, x) for x in xs]
        assert vals == sorted(vals)


class TestWelchCi95:
    def test_known_interval(self):
        """a=[6,7,8,9,10] mean 8 sd ~1.58; b=[1,2,3,4,5] mean 3 — delta 5.
        df≈8, tc≈2.306, se≈1 → half≈2.306 → CI ≈ (2.69, 7.31)."""
        lo, hi = welch_ci95([6, 7, 8, 9, 10], [1, 2, 3, 4, 5])
        assert (lo, hi) == pytest.approx((2.69, 7.31), abs=0.02)

    def test_identical_groups_interval_touches_zero(self):
        a = [3.0, 4.0, 5.0, 6.0]
        lo, hi = welch_ci95(a, a)
        assert lo < 0 < hi
        assert lo == pytest.approx(-hi)  # symmetric around delta=0

    def test_insufficient_n_returns_none(self):
        assert welch_ci95([1], [1, 2, 3]) is None
        assert welch_ci95([1, 2], [3]) is None
        assert welch_ci95([], [1, 2]) is None

    def test_zero_variance_both_sides_none(self):
        """se2 == 0 → uncomputable, not (0,0) lying about precision."""
        assert welch_ci95([5, 5, 5], [5, 5, 5]) is None

    def test_one_zero_variance_still_computable(self):
        """sa=0, sb>0 → df_den>0 → real interval (kills the df_den branch)."""
        ci = welch_ci95([8.0, 8.0, 8.0], [1, 2, 3, 4, 5])
        assert ci is not None
        lo, hi = ci
        assert lo < 5.0 < hi  # delta = 8 - 3 = 5 inside interval

    def test_ci_brackets_delta(self):
        a = [10.0, 11.0, 12.0, 13.0]
        b = [1.0, 2.0, 3.0]
        lo, hi = welch_ci95(a, b)
        delta = 11.5 - 2.0
        assert lo < delta < hi

    def test_rounded_to_2dp(self):
        lo, hi = welch_ci95([1.111, 2.222, 3.333], [0.0, 1.0, 2.0, 3.0])
        assert lo == round(lo, 2) and hi == round(hi, 2)


class TestBetaMachineryDirect:
    """Direct _betai/_betacf coverage — kills deep mutants in the
    continued-fraction and boundary branches that public APIs hide."""

    def test_betai_known_values(self):
        from soar_lab.domain.statistics import _betai
        assert _betai(1.0, 1.0, 0.5) == pytest.approx(0.5, abs=1e-12)
        assert _betai(2.0, 2.0, 0.5) == pytest.approx(0.5, abs=1e-12)
        assert _betai(2.0, 3.0, 0.4) == pytest.approx(0.5248, abs=1e-10)
        assert _betai(3.0, 2.0, 0.6) == pytest.approx(0.4752, abs=1e-10)
        assert _betai(0.5, 0.5, 0.3) == pytest.approx(0.36901011956554497, abs=1e-10)

    def test_betai_boundaries(self):
        from soar_lab.domain.statistics import _betai
        assert _betai(2.0, 3.0, 0.0) == 0.0
        assert _betai(2.0, 3.0, -0.5) == 0.0
        assert _betai(2.0, 3.0, 1.0) == 1.0
        assert _betai(2.0, 3.0, 1.5) == 1.0

    def test_betai_symmetric_switch(self):
        """x >= (a+1)/(a+b+2) takes the mirrored betacf(b,a,1-x) path —
        swapping operands is observable."""
        from soar_lab.domain.statistics import _betai
        # a<b, x in upper region: exercises the mirrored branch
        assert _betai(2.0, 5.0, 0.8) == pytest.approx(1.0 - _betai(5.0, 2.0, 0.2), abs=1e-12)
        # and its concrete value (Beta(2,5) CDF at .8 — closed form)
        assert _betai(2.0, 5.0, 0.8) == pytest.approx(0.9984, abs=1e-12)

    def test_betacf_direct_converged(self):
        from soar_lab.domain.statistics import _betai
        # betacf is only reachable through betai; verify the h product
        # chain end-to-end with a value that requires >2 iterations
        assert _betai(5.0, 2.0, 0.65) == pytest.approx(0.31907992187500045, abs=1e-12)

    def test_betacf_closed_form_direct(self):
        """Pin ``_betacf`` itself — qab/qap/qam init mutants shift every
        convergent of the continued fraction."""
        from soar_lab.domain.statistics import _betacf

        assert _betacf(2.0, 3.0, 0.5) == pytest.approx(3.666666666666667, abs=1e-12)
        assert _betacf(1.5, 2.5, 0.7) == pytest.approx(9.29428866620596, abs=1e-10)
        assert _betacf(5.0, 1.0, 0.3) == pytest.approx(1.4285714285714286, abs=1e-12)
        assert _betacf(10.0, 10.0, 0.5) == pytest.approx(5.675463855030413, abs=1e-12)

    def test_t_cdf_direct_values(self):
        from soar_lab.domain.statistics import _t_cdf

        assert _t_cdf(0.0, 10) == 0.5
        assert _t_cdf(1.5, 20) == pytest.approx(0.9253821144153747, abs=1e-12)
        assert _t_cdf(-2.0, 5) == pytest.approx(0.05096973941492897, abs=1e-12)

    def test_t_critical_975_direct_values(self):
        from soar_lab.domain.statistics import t_critical_975

        assert t_critical_975(1) == pytest.approx(12.706204736174659, abs=1e-9)
        assert t_critical_975(5) == pytest.approx(2.570581835636312, abs=1e-12)
        assert t_critical_975(30) == pytest.approx(2.0422724563012267, abs=1e-12)
        assert t_critical_975(1000) == pytest.approx(1.9623390808264358, abs=1e-9)


class TestCanTransition:
    def test_legal_forward(self):
        from soar_lab.domain.test_jobs import can_transition
        assert can_transition("QUEUED", "STARTING") is True
        assert can_transition("RUNNING", "FINISHING") is True

    def test_illegal_skip(self):
        from soar_lab.domain.test_jobs import can_transition
        assert can_transition("QUEUED", "RUNNING") is False
        assert can_transition("FINISHING", "RUNNING") is False

    def test_terminal_rejects_everything(self):
        from soar_lab.domain.test_jobs import can_transition
        for term in ("COMPLETED", "FAILED", "CANCELLED", "TIMEOUT", "INTERRUPTED"):
            assert can_transition(term, "RUNNING") is False
            assert can_transition(term, "QUEUED") is False

    def test_unknown_state_no_exits(self):
        from soar_lab.domain.test_jobs import can_transition
        assert can_transition("BOGUS", "QUEUED") is False
        assert can_transition("BOGUS", "BOGUS") is False
