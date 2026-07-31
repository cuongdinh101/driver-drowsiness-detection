from pathlib import Path

import session_report as report_module
from session_report import _risk_level, generate_report


def test_risk_levels():
    assert _risk_level(alert_count=0, max_fatigue=10) == "LOW"
    assert _risk_level(alert_count=2, max_fatigue=10) == "MEDIUM"
    assert _risk_level(alert_count=0, max_fatigue=70) == "HIGH"


def test_generate_report_creates_summary_file(tmp_path, monkeypatch):
    monkeypatch.setattr(report_module, "REPORTS_DIR", str(tmp_path))
    monkeypatch.setattr(report_module.time, "time", lambda: 160.0)

    path = Path(generate_report(
        session_start=100.0,
        alert_count=2,
        yawn_count=3,
        max_fatigue=45.0,
        avg_fatigue=20.5,
        log_path="/tmp/session.csv",
    ))
    text = path.read_text(encoding="utf-8")

    assert path.exists()
    assert "Session Duration: 1m 00s" in text
    assert "DROWSY Alerts   : 2" in text
    assert "Yawns Detected  : 3" in text
    assert "Risk Level      : [ MEDIUM ]" in text
