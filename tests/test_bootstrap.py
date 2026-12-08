"""The bootstrap of scripts/bootstrap.py on made-up errors: no dataset needed."""

import numpy as np
import pytest
from bootstrap import cluster_of, paired_bootstrap


def test_cluster_of():
    assert cluster_of("stf", "2018-02-12_15-39-23_00100") == "2018-02-12_15-39-23"
    assert cluster_of("shift", "0116-4859/00000000") == "0116-4859"
    assert cluster_of("kitti", "000007") == "000007"


def test_paired_bootstrap():
    # Every vehicle of the first variant is wrong by 0.05 less: the difference is -0.05 in every draw.
    second = np.array([0.10, 0.20, 0.30, 0.15])
    mean, low, high = paired_bootstrap(second - 0.05, second, ["a", "a", "b", "c"])
    assert (mean, low, high) == pytest.approx((-0.05, -0.05, -0.05))
    # Whole recordings are drawn: a recording that is much worse widens the interval on both sides of the mean.
    first = np.array([0.0, 0.0, 0.0, 0.0, 0.4, 0.4])
    mean, low, high = paired_bootstrap(first, np.zeros(6), ["a", "a", "b", "b", "c", "c"])
    assert mean == pytest.approx(0.4 / 3)
    assert low < mean < high
    assert low >= 0 and high == pytest.approx(0.4)  # The worst draw: recording "c" three times.
