import numpy as np
import pytest

from detector import (
    _compute_closure_ear,
    _compute_ear,
    _compute_mar,
    _euclidean,
)


def test_euclidean_distance():
    assert _euclidean(np.array([0, 0]), np.array([3, 4])) == pytest.approx(5.0)


def test_ear_for_symmetric_open_eye():
    points = np.array([
        [0, 0], [1, 1], [3, 1], [4, 0], [3, -1], [1, -1],
    ], dtype=np.float32)
    assert _compute_ear(points) == pytest.approx(0.5)


def test_ear_returns_zero_for_zero_width_eye():
    points = np.zeros((6, 2), dtype=np.float32)
    assert _compute_ear(points) == 0.0


def test_mar_uses_mean_vertical_distance():
    points = {
        13: np.array([2, 1]), 14: np.array([2, 3]),
        78: np.array([0, 2]), 308: np.array([4, 2]),
        82: np.array([1, 1]), 87: np.array([1, 3]),
        312: np.array([3, 1]), 317: np.array([3, 3]),
    }
    assert _compute_mar(points) == pytest.approx(0.5)


def test_mar_returns_zero_for_zero_width_mouth():
    point = np.array([1, 1])
    points = {index: point for index in (13, 14, 78, 308, 82, 87, 312, 317)}
    assert _compute_mar(points) == 0.0


def test_closure_ear_uses_more_closed_eye():
    assert _compute_closure_ear(left_ear=0.10, right_ear=0.32) == 0.10
