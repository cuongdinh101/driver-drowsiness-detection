from unittest.mock import patch

import numpy as np
import pytest

import main
from config import (
    CALIBRATION_FACTOR,
    CALIBRATION_MIN_SAMPLES,
    CALIBRATION_THRESHOLD_MAX,
    CALIBRATION_THRESHOLD_MIN,
    EAR_THRESHOLD,
)


class FakeCapture:
    def read(self):
        return True, np.zeros((120, 160, 3), dtype=np.uint8)


class FakeDetector:
    def __init__(self, ear=0.32, face_detected=True):
        self.ear = ear
        self.face_detected = face_detected

    def process_frame(self, frame):
        return {
            "face_detected": self.face_detected,
            "ear": self.ear if self.face_detected else 0.0,
            "left_eye_points": [],
            "right_eye_points": [],
        }


def test_calibration_can_be_cancelled_with_q():
    with patch("main.cv2.imshow"), patch("main.cv2.waitKey", return_value=ord("q")):
        assert main.run_calibration(FakeCapture(), FakeDetector()) is None


def test_calibration_falls_back_when_samples_are_insufficient(monkeypatch):
    times = iter([0.0, 6.0])
    monkeypatch.setattr(main.time, "time", lambda: next(times))

    result = main.run_calibration(FakeCapture(), FakeDetector())

    assert result == (EAR_THRESHOLD, 0.0, 0, False)


def test_calibration_computes_personal_threshold(monkeypatch):
    samples_needed = CALIBRATION_MIN_SAMPLES
    call_count = {"value": 0}

    def fake_time():
        call_count["value"] += 1
        if call_count["value"] <= samples_needed + 1:
            return call_count["value"] * 0.01
        return 6.0

    monkeypatch.setattr(main.time, "time", fake_time)
    with patch("main.cv2.imshow"), patch("main.cv2.waitKey", return_value=-1):
        threshold, average, count, calibrated = main.run_calibration(
            FakeCapture(), FakeDetector(ear=0.32)
        )

    assert calibrated is True
    assert count >= samples_needed
    assert average == pytest.approx(0.32)
    assert threshold == round(0.32 * CALIBRATION_FACTOR, 4)


def test_calibration_rejects_blink_and_tracking_outliers():
    normal_samples = [0.32] * 40
    samples = normal_samples + [0.11, 0.12, 0.80, 0.95]

    threshold, baseline, clean_count = main.calculate_calibrated_threshold(samples)

    assert baseline == pytest.approx(0.32)
    assert threshold == round(0.32 * CALIBRATION_FACTOR, 4)
    assert clean_count >= len(normal_samples)


def test_calibration_threshold_is_clamped_to_safe_range():
    low_threshold, _, _ = main.calculate_calibrated_threshold([0.20] * 40)
    high_threshold, _, _ = main.calculate_calibrated_threshold([0.60] * 40)

    assert low_threshold == CALIBRATION_THRESHOLD_MIN
    assert high_threshold == CALIBRATION_THRESHOLD_MAX


def test_empty_calibration_samples_use_default_threshold():
    assert main.calculate_calibrated_threshold([]) == (EAR_THRESHOLD, 0.0, 0)
