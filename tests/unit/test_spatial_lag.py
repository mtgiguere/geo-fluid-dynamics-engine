"""Tests for the spatial lag model (SAR) — Module 1's first predictive model.

    y = rho * W y + X beta + epsilon

rho is the spatial transmission coefficient: how much of a county's outcome
arrives from its neighbors after its own covariates have spoken. Estimated
by maximum likelihood (OLS on a model with W y on the right is biased —
the lag is endogenous by construction).

No seeds anywhere (TDD_CONTRACT.md RED FLAG 3). The estimator is verified
by NOISE-FREE RECOVERY: build a world where y = (I - rho0 W)^-1 X beta0
exactly, and demand the estimate hands back rho0 and beta0. At the true
parameters the residual is zero and the likelihood unbounded above — any
correct maximizer must land there, deterministically.
"""

import numpy as np
import pandas as pd
import pytest
from hypothesis import assume, given, settings
from hypothesis import strategies as st

from geofluid.spatial.lag import fit_spatial_lag
from geofluid.spatial.weights import spatial_weights

# An 8-county ring: every county has two neighbors, no islands.
_RING_FIPS = [f"{i:05d}" for i in range(8)]
_RING = {
    f: frozenset({_RING_FIPS[(i - 1) % 8], _RING_FIPS[(i + 1) % 8]})
    for i, f in enumerate(_RING_FIPS)
}
# A fixed, deliberately non-symmetric covariate pattern (not an eigenvector
# of the ring, not constant, not centered).
_X1 = [0.3, -1.2, 2.0, 0.7, -0.4, 1.5, -2.1, 0.9]


def _sar_world(rho: float, intercept: float, slope: float) -> tuple[pd.Series, pd.DataFrame]:
    """The exact SAR world: y = (I - rho W)^-1 (intercept + slope * x1)."""
    matrix, order = spatial_weights(_RING)
    x1 = pd.Series(dict(zip(_RING_FIPS, _X1, strict=True))).loc[order].to_numpy()
    xb = intercept + slope * x1
    y = np.linalg.solve(np.eye(len(order)) - rho * matrix, xb)
    return (
        pd.Series(y, index=order),
        pd.DataFrame({"x1": x1}, index=pd.Index(order, name="fips")),
    )


def test_noise_free_sar_world_recovers_rho_and_beta() -> None:
    """rho0 = 0.6, beta0 = (intercept 2.0, slope 0.5): the estimate must land
    on the truth. Tolerance reflects the rho search grid, not noise."""
    y, x = _sar_world(rho=0.6, intercept=2.0, slope=0.5)

    fit = fit_spatial_lag(y, x, _RING)

    assert abs(fit.rho - 0.6) < 1e-3
    assert abs(fit.beta["intercept"] - 2.0) < 1e-2
    assert abs(fit.beta["x1"] - 0.5) < 1e-2


def test_inferential_outputs_are_pinned_not_just_rho_and_beta() -> None:
    """Mutation testing (2026-06-13) found fit_spatial_lag's n / loglik /
    loglik_null / lr_pvalue entirely unasserted — mutations to them survived.
    Pin what is robustly checkable under the no-seed rule: the usable count,
    that adding rho improves the likelihood, and that a strong-rho world
    decisively rejects rho=0. (sigma2's magnitude needs noise to pin, which
    the no-seed rule precludes — noted, not faked.)"""
    y, x = _sar_world(rho=0.6, intercept=2.0, slope=0.5)

    fit = fit_spatial_lag(y, x, _RING)

    assert fit.n == 8  # one row per usable ring county
    assert fit.loglik > fit.loglik_null  # rho improves the fit over rho=0
    assert fit.lr_pvalue < 1e-6  # rho=0 is decisively rejected


def test_world_without_spillover_recovers_rho_of_zero() -> None:
    """rho0 = 0: y is pure demographics. The estimator must NOT hallucinate
    transmission — rho lands on zero and beta on the truth."""
    y, x = _sar_world(rho=0.0, intercept=-1.0, slope=1.25)

    fit = fit_spatial_lag(y, x, _RING)

    assert abs(fit.rho) < 1e-3
    assert abs(fit.beta["intercept"] - (-1.0)) < 1e-2
    assert abs(fit.beta["x1"] - 1.25) < 1e-2


def test_durbin_recovers_rho_own_and_neighbor_coefficients() -> None:
    """The Spatial Durbin model (durbin=True) adds neighbors' covariates W·X
    to the design — the honesty check on rho: does outcome transmission
    survive controlling for the NEIGHBORS' demographics, not just a county's
    own? Noise-free SDM world: y = (I - rho0 W)^-1 (intercept + slope·x1 +
    theta·(W x1)). The fit must recover rho0, the own-coefficient slope0, and
    the neighbor-coefficient theta0 (reported as x1_wx)."""
    matrix, order = spatial_weights(_RING)
    x1 = pd.Series(dict(zip(_RING_FIPS, _X1, strict=True))).loc[order].to_numpy()
    wx1 = matrix @ x1
    xb = 2.0 + 0.5 * x1 + 0.8 * wx1  # intercept, own slope, neighbor coefficient
    y = pd.Series(np.linalg.solve(np.eye(len(order)) - 0.6 * matrix, xb), index=order)
    x = pd.DataFrame({"x1": x1}, index=pd.Index(order, name="fips"))

    fit = fit_spatial_lag(y, x, _RING, durbin=True)

    assert abs(fit.rho - 0.6) < 1e-3
    assert abs(fit.beta["x1"] - 0.5) < 1e-2
    assert abs(fit.beta["x1_wx"] - 0.8) < 1e-2


# deadline=None: each example fits the SAR model TWICE, and a fit is a
# 2001-point grid search plus an eigvalsh (~27ms each, legitimately). The
# default 200ms per-example deadline is a heuristic for ACCIDENTALLY slow
# code; under CPU contention (a parallel lint/commit) an example spikes past
# it and the test flakes on timing, not correctness. The outcome stays
# deterministic — only the timing guard is removed.
@settings(deadline=None)
@given(
    rho=st.floats(-0.8, 0.9),
    scale=st.one_of(st.floats(0.05, 20), st.floats(-20, -0.05)),
)
def test_scaling_y_scales_beta_but_never_rho(rho: float, scale: float) -> None:
    """Property: measuring y in different units (points vs fractions, either
    sign) scales beta and leaves rho untouched — spatial transmission is a
    proportion, not an amount. Holds for any true rho and any nonzero
    scale."""
    assume(abs(rho) > 1e-3)
    y, x = _sar_world(rho=rho, intercept=1.0, slope=0.75)

    base = fit_spatial_lag(y, x, _RING)
    scaled = fit_spatial_lag(scale * y, x, _RING)

    assert abs(base.rho - scaled.rho) < 2e-3
    assert abs(scaled.beta["x1"] - scale * base.beta["x1"]) < 1e-2 * max(1.0, abs(scale))


def test_rho_is_the_peak_of_the_likelihood_not_the_nearest_grid_point() -> None:
    """The fit searches rho on a grid about 0.001 apart and then refines. Here
    the likelihood is written out from its definition,

        ln|I - rho W| - (n / 2) ln(SSE(rho)),

    and scanned at steps of 1e-6 around the answer. With noise in y the peak
    falls between grid points, so a fit that skips the refinement, or steps
    the wrong way, misses it by more than the 1e-5 allowed."""
    matrix, order = spatial_weights(_RING)
    y = np.array([1.0, 2.5, 0.3, 1.9, 3.1, 2.2, -0.4, 1.1])
    x = pd.DataFrame({"x1": _X1}, index=order)
    fit = fit_spatial_lag(pd.Series(y, index=order), x, _RING)

    design = np.column_stack([np.ones(8), _X1])
    leave_out = np.eye(8) - design @ np.linalg.pinv(design)

    def loglik(rho: float) -> float:
        step = np.eye(8) - rho * matrix
        residual = leave_out @ step @ y
        return float(np.linalg.slogdet(step)[1] - 4 * np.log(residual @ residual))

    scan = fit.rho + np.arange(-2000, 2001) * 1e-6
    peak = scan[int(np.argmax([loglik(r) for r in scan]))]
    assert abs(fit.rho - peak) < 1e-5


def test_a_one_way_neighbour_map_stops_the_fit() -> None:
    """The fast eigenvalue step is only true when neighbours are mutual. On a
    nearest-lookalikes map A can point at B while B points elsewhere, and the
    fit returned a number that was simply wrong. It stops and names the pair."""
    one_way = {"A": frozenset({"B"}), "B": frozenset({"C"}), "C": frozenset({"B"})}
    index = pd.Index(["A", "B", "C"], name="fips")

    with pytest.raises(ValueError, match=r"A.*B"):
        fit_spatial_lag(
            pd.Series([1.0, 2.0, 0.5], index=index),
            pd.DataFrame({"x1": [0.1, 0.7, 0.2]}, index=index),
            one_way,
        )
