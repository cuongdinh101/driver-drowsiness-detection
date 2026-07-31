import pytest

from main import parse_args


def test_cli_defaults():
    args = parse_args([])
    assert args.camera == 0
    assert args.skip_calibration is False
    assert args.ear_threshold is None
    assert args.auto_screenshot is False


def test_cli_accepts_camera_id():
    assert parse_args(["--camera", "2"]).camera == 2


def test_cli_accepts_skip_calibration():
    assert parse_args(["--skip-calibration"]).skip_calibration is True


def test_cli_accepts_manual_ear_threshold():
    assert parse_args(["--ear-threshold", "0.24"]).ear_threshold == 0.24


def test_cli_accepts_auto_screenshot():
    assert parse_args(["--auto-screenshot"]).auto_screenshot is True


@pytest.mark.parametrize("value", ["-1", "-20"])
def test_cli_rejects_negative_camera_id(value):
    with pytest.raises(SystemExit):
        parse_args(["--camera", value])


@pytest.mark.parametrize("value", ["0", "1", "-0.1", "1.5"])
def test_cli_rejects_invalid_ear_threshold(value):
    with pytest.raises(SystemExit):
        parse_args(["--ear-threshold", value])
