from pathlib import Path

import numpy as np
import pytest

import main


def test_save_screenshot_creates_png(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "SCREENSHOTS_DIR", str(tmp_path))
    frame = np.zeros((32, 48, 3), dtype=np.uint8)

    path = Path(main.save_screenshot(frame))

    assert path.exists()
    assert path.suffix == ".png"
    assert path.stat().st_size > 0


def test_save_screenshot_reports_write_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "SCREENSHOTS_DIR", str(tmp_path))
    monkeypatch.setattr(main.cv2, "imwrite", lambda path, frame: False)

    with pytest.raises(OSError, match="could not write screenshot"):
        main.save_screenshot(np.zeros((2, 2, 3), dtype=np.uint8))
