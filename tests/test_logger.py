import csv
from pathlib import Path

import logger as logger_module
from logger import DrowsinessLogger


def test_logger_writes_session_and_detection_events(tmp_path, monkeypatch):
    monkeypatch.setattr(logger_module, "LOG_DIR", str(tmp_path))
    session_logger = DrowsinessLogger()
    session_logger.log_session_start()
    session_logger.log_event(
        DrowsinessLogger.EVENT_DROWSY_ALERT,
        ear=0.12345,
        mar=0.54321,
        state="DROWSY",
        details="test alert",
    )
    session_logger.log_session_end(alert_count=1, yawn_count=0)
    path = Path(session_logger.log_path)
    session_logger.close()

    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    assert [row["event_type"] for row in rows] == [
        "SESSION_START", "DROWSY_ALERT", "SESSION_END",
    ]
    assert rows[1]["ear_value"] == "0.1235"
    assert rows[1]["mar_value"] == "0.5432"
    assert rows[1]["state"] == "DROWSY"


def test_logger_context_manager_closes_file(tmp_path, monkeypatch):
    monkeypatch.setattr(logger_module, "LOG_DIR", str(tmp_path))
    with DrowsinessLogger() as session_logger:
        path = Path(session_logger.log_path)
    assert path.exists()
    assert session_logger._file.closed
