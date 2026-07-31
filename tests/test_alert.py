import pytest

from alert import AlertSystem
from config import (
    EAR_DROWSY_SECONDS,
    EAR_WARNING_SECONDS,
    FATIGUE_DECAY_RATE,
    FATIGUE_YAWN_BONUS,
    MAR_THRESHOLD,
    MAR_YAWN_SECONDS,
)


@pytest.fixture
def alert():
    return AlertSystem(ear_threshold=0.25)


def test_normal_state_with_open_eyes(alert):
    assert alert.update(0.30, 0.10, True, now=0.0) == AlertSystem.STATE_NORMAL


def test_warning_after_required_time(alert):
    alert.update(0.10, 0.10, True, now=0.0)
    state = alert.update(0.10, 0.10, True, now=EAR_WARNING_SECONDS)
    assert state == AlertSystem.STATE_WARNING


def test_drowsy_alert_is_counted_once(alert):
    alert.update(0.10, 0.10, True, now=0.0)
    alert.update(0.10, 0.10, True, now=EAR_WARNING_SECONDS)
    state = alert.update(0.10, 0.10, True, now=EAR_DROWSY_SECONDS)
    assert state == AlertSystem.STATE_DROWSY
    assert alert.alert_count == 1

    alert.update(0.10, 0.10, True, now=EAR_DROWSY_SECONDS + 1.0)
    assert alert.alert_count == 1


def test_second_drowsy_event_is_counted(alert):
    alert.update(0.10, 0.10, True, now=0.0)
    alert.update(0.10, 0.10, True, now=EAR_WARNING_SECONDS)
    alert.update(0.10, 0.10, True, now=EAR_DROWSY_SECONDS)
    alert.update(0.30, 0.10, True, now=1.0)
    alert.update(0.10, 0.10, True, now=1.1)
    alert.update(0.10, 0.10, True, now=1.1 + EAR_WARNING_SECONDS)
    alert.update(0.10, 0.10, True, now=1.1 + EAR_DROWSY_SECONDS)
    assert alert.alert_count == 2


def test_yawn_is_counted_once_and_adds_fatigue(alert):
    alert.update(0.30, 0.90, True, now=0.0)
    alert.update(0.30, 0.90, True, now=MAR_YAWN_SECONDS)
    assert alert.yawn_detected is True
    assert alert.yawn_count == 1
    assert alert.fatigue_score == pytest.approx(FATIGUE_YAWN_BONUS)

    alert.update(0.30, 0.90, True, now=MAR_YAWN_SECONDS + 1.0)
    assert alert.yawn_count == 1


def test_moderate_mouth_opening_can_trigger_yawn(alert):
    mar = MAR_THRESHOLD + 0.01
    alert.update(0.30, mar, True, now=0.0)
    alert.update(0.30, mar, True, now=MAR_YAWN_SECONDS)

    assert alert.yawn_detected is True
    assert alert.yawn_count == 1


def test_fatigue_is_clamped_between_zero_and_one_hundred(alert):
    for tick in range(41):
        alert.update(0.10, 0.10, True, now=tick * 0.25)
    assert alert.fatigue_score == 100.0

    for tick in range(1, 161):
        alert.update(0.30, 0.10, True, now=10.0 + tick * 0.25)
    assert alert.fatigue_score == 0.0


def test_no_face_decays_fatigue_and_resets_edges(alert):
    alert.update(0.10, 0.10, True, now=0.0)
    alert.update(0.10, 0.10, True, now=EAR_WARNING_SECONDS)
    alert.update(0.10, 0.10, True, now=EAR_DROWSY_SECONDS)
    before = alert.fatigue_score
    lost_at = EAR_DROWSY_SECONDS + 0.5

    state = alert.update(0.0, 0.0, False, now=lost_at)

    assert state == AlertSystem.STATE_NORMAL
    assert alert.fatigue_score == pytest.approx(
        max(0.0, before - FATIGUE_DECAY_RATE * 0.5)
    )
    assert alert._prev_state == AlertSystem.STATE_NORMAL
    assert alert._prev_yawn is False


def test_detection_timing_is_independent_of_frame_count(alert):
    for timestamp in (0.0, 0.05, 0.20, EAR_WARNING_SECONDS):
        state = alert.update(0.10, 0.10, True, now=timestamp)
    assert state == AlertSystem.STATE_WARNING

    state = alert.update(0.10, 0.10, True, now=EAR_DROWSY_SECONDS)
    assert state == AlertSystem.STATE_DROWSY


def test_long_tracking_gap_does_not_trigger_false_alert(alert):
    alert.update(0.10, 0.10, True, now=0.0)
    state = alert.update(0.10, 0.10, True, now=10.0)

    assert state == AlertSystem.STATE_NORMAL
    assert alert.alert_count == 0


def test_reset_all_clears_counts_fatigue_and_timers(alert):
    alert.update(0.10, 0.10, True, now=0.0)
    alert.update(0.10, 0.10, True, now=EAR_WARNING_SECONDS)
    alert.update(0.10, 0.90, True, now=EAR_DROWSY_SECONDS)
    alert.update(
        0.10,
        0.90,
        True,
        now=EAR_DROWSY_SECONDS + MAR_YAWN_SECONDS,
    )
    alert.reset_all()

    assert alert.state == AlertSystem.STATE_NORMAL
    assert alert.alert_count == 0
    assert alert.yawn_count == 0
    assert alert.fatigue_score == 0.0
    assert alert._eye_closed_since is None
    assert alert._mouth_open_since is None
    assert alert._last_update_time is None
