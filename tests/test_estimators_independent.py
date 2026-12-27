"""Independent numerical validation of estimators against hand-derived closed forms and statsmodels.OLS."""

from __future__ import annotations

import numpy as np
import pytest
import statsmodels.api as sm

from src.estimators import (
    compute_h1_daily_efficiency,
    compute_h2_realized_spread,
    compute_h3_client_volume_share,
    compute_h5_client_mo_share,
    compute_h6_client_gtr,
    ols_annualized_pct_change,
    score_perignon,
)


def test_ols_exact_linear_trend_closed_form():
    # y = 10 + 2 * (year - 2000) -> mean(y) = 14, slope = 2, RSS = 0, SE = 0
    years = np.array([2000, 2001, 2002, 2003, 2004], dtype=float)
    vals = np.array([10.0, 12.0, 14.0, 16.0, 18.0], dtype=float)
    beta, se, t = ols_annualized_pct_change(years, vals)
    assert np.isclose(beta, (2.0 / 14.0) * 100.0, rtol=1e-12)
    assert se == 0.0
    assert np.isposinf(t)


def test_ols_matches_statsmodels_exactly():
    years = np.array([2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016], dtype=float)
    vals = np.array([6.5, 5.9, 6.1, 5.4, 5.0, 4.9, 4.3, 4.1], dtype=float)
    beta, se, t = ols_annualized_pct_change(years, vals)

    X = sm.add_constant(years)
    res = sm.OLS(vals, X).fit()
    denom = abs(float(np.mean(vals)))
    assert np.isclose(beta, res.params[1] / denom * 100.0, rtol=1e-12)
    assert np.isclose(se, res.bse[1] / denom * 100.0, rtol=1e-12)
    assert np.isclose(t, res.tvalues[1], rtol=1e-12)


def test_ols_matches_statsmodels_negative_mean():
    years = np.array([2010, 2011, 2012, 2013, 2014], dtype=float)
    vals = np.array([-12.0, -10.5, -10.0, -9.0, -8.5], dtype=float)  # rising toward zero
    beta, se, t = ols_annualized_pct_change(years, vals)
    X = sm.add_constant(years)
    res = sm.OLS(vals, X).fit()
    denom = abs(float(np.mean(vals)))
    assert beta > 0  # upward slope relative to |mean|
    assert np.isclose(beta, res.params[1] / denom * 100.0, rtol=1e-12)
    assert np.isclose(se, res.bse[1] / denom * 100.0, rtol=1e-12)


def test_ols_constant_series_gives_zero_slope_and_se():
    years = np.array([2010, 2011, 2012, 2013], dtype=float)
    vals = np.array([5.0, 5.0, 5.0, 5.0], dtype=float)
    beta, se, t = ols_annualized_pct_change(years, vals)
    assert beta == 0.0 and se == 0.0 and t == 0.0


def test_ols_input_order_invariance():
    years = np.array([2007, 2008, 2009, 2010, 2011, 2012], dtype=float)
    vals = np.array([1.2, 1.5, 1.4, 1.9, 2.0, 2.3], dtype=float)
    perm = np.array([4, 1, 5, 0, 3, 2])
    assert ols_annualized_pct_change(years, vals) == pytest.approx(
        ols_annualized_pct_change(years[perm], vals[perm]), rel=1e-13
    )


def test_ols_pure_multiplicative_scale_invariance():
    years = np.array([2009, 2010, 2011, 2012, 2013], dtype=float)
    vals = np.array([7.0, 6.2, 5.9, 5.1, 4.8], dtype=float)
    b1, s1, t1 = ols_annualized_pct_change(years, vals)
    b2, s2, t2 = ols_annualized_pct_change(years, 0.5 * vals)
    assert np.isclose(b1, b2, rtol=1e-13)
    assert np.isclose(s1, s2, rtol=1e-13)
    assert np.isclose(t1, t2, rtol=1e-13)


@pytest.mark.parametrize(
    "years,vals",
    [
        ([2010, 2011], [1.0, 2.0]),                      # n < 3
        ([2010, 2011, 2012], [0.0, 0.0, 0.0]),           # zero mean
        ([2010, 2011, 2012], [-1.0, 0.0, 1.0]),          # exact zero mean
        ([2010, 2011, 2012], [1.0, np.nan, 3.0]),        # NaN
        ([2010, 2011, 2012], [1.0, np.inf, 3.0]),        # inf
        ([2010, 2010, 2010], [1.0, 2.0, 3.0]),           # zero x variance
        ([2010, 2011, 2012], [1.0, 2.0]),                # mismatched length
    ],
)
def test_ols_rejects_invalid_inputs(years, vals):
    with pytest.raises(ValueError):
        ols_annualized_pct_change(np.array(years, dtype=float), np.array(vals, dtype=float))


def test_h3_client_volume_share_closed_form():
    # A has 3+7=10 contracts; M has 10; P has 20 -> total 40 -> 10/40 = 0.25
    sizes = np.array([3, 7, 10, 20], dtype=np.int32)
    roles = np.array([0, 0, 1, 2], dtype=np.int8)
    assert np.isclose(compute_h3_client_volume_share(sizes, roles), 0.25, rtol=1e-15)


def test_h5_client_mo_share_closed_form_blank_handling():
    # Client rows: Y, N, blank(-1); non-client row: Y
    roles = np.array([0, 0, 0, 1], dtype=np.int8)
    aggs = np.array([1, 0, -1, 1], dtype=np.int8)
    assert np.isclose(compute_h5_client_mo_share(roles, aggs, filter_blank=True), 0.5, rtol=1e-15)
    assert np.isclose(compute_h5_client_mo_share(roles, aggs, filter_blank=False), 1.0 / 3.0, rtol=1e-15)


def test_h6_client_gtr_closed_form_and_sign_flip():
    # Single day, EOD price = 110. Client buyer at 100 (sz=2) -> PnL=+200, notional=2000 -> +1000 bps
    day_id = np.array([1, 1, 1], dtype=np.int8)
    price = np.array([100.0, 105.0, 110.0])
    size = np.array([2, 1, 1], dtype=np.int32)
    is_buyer = np.array([1, 0, 1], dtype=np.int8)
    roles = np.array([0, 1, 1], dtype=np.int8)  # only trade 0 is client
    gtr = compute_h6_client_gtr(day_id, price, size, is_buyer, roles, sign_flip=False, multiplier=10.0)
    gtr_flip = compute_h6_client_gtr(day_id, price, size, is_buyer, roles, sign_flip=True, multiplier=10.0)
    assert np.isclose(gtr, 1000.0, rtol=1e-12)
    assert np.isclose(gtr_flip, -1000.0, rtol=1e-12)
    # Pure multiplier invariance in ratio:
    gtr_mult1 = compute_h6_client_gtr(day_id, price, size, is_buyer, roles, sign_flip=False, multiplier=1.0)
    assert np.isclose(gtr, gtr_mult1, rtol=1e-12)


def test_h2_realized_spread_half_vs_full_factor_closed_form():
    # 12 rows spanning 10 minutes; aggressive buyer at 100.0, price 5 min later = 99.5
    ts_ms = np.arange(12, dtype=np.int64) * 60_000
    day_id = np.ones(12, dtype=np.int8)
    price = np.array([100.0] * 5 + [99.5] * 7)
    is_buyer = np.ones(12, dtype=np.int8)
    agg = np.array([1] + [0] * 11, dtype=np.int8)
    full_rs = compute_h2_realized_spread(ts_ms, day_id, price, is_buyer, agg, spread_factor=2.0)
    half_rs = compute_h2_realized_spread(ts_ms, day_id, price, is_buyer, agg, spread_factor=1.0)
    expected_full = 2.0 * 1.0 * (100.0 - 99.5) / 100.0 * 10000.0  # 100 bps
    assert np.isclose(full_rs, expected_full, rtol=1e-12)
    assert np.isclose(half_rs, 0.5 * expected_full, rtol=1e-12)


def test_score_perignon_thresholds():
    assert score_perignon(10.0, 1.0, 10.0, 1.0)[0] == 100
    assert score_perignon(10.5, 1.0, 10.0, 1.0)[0] == 75
    assert score_perignon(12.0, 1.0, 10.0, 1.0)[0] == 50  # 1 large diff
    assert score_perignon(12.0, 2.0, 10.0, 1.0)[0] == 25  # 2 large diffs
    assert score_perignon(None, 1.0, 10.0, 1.0)[0] == 0
    assert score_perignon(np.nan, 1.0, 10.0, 1.0)[0] == 0
    assert score_perignon(-10.0, 1.0, 10.0, 1.0)[3] is True  # sign flip = consequential
