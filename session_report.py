# session_report.py — End-of-session summary: risk assessment and report file

import os
import time
from datetime import datetime

from config import (
    REPORTS_DIR,
    RISK_HIGH_ALERTS, RISK_MEDIUM_ALERTS,
    RISK_HIGH_FATIGUE, RISK_MEDIUM_FATIGUE,
)


def _risk_level(alert_count: int, max_fatigue: float) -> str:
    if alert_count >= RISK_HIGH_ALERTS or max_fatigue >= RISK_HIGH_FATIGUE:
        return "HIGH"
    if alert_count >= RISK_MEDIUM_ALERTS or max_fatigue >= RISK_MEDIUM_FATIGUE:
        return "MEDIUM"
    return "LOW"


_RECOMMENDATIONS = {
    "LOW":    "Safe to continue driving.",
    "MEDIUM": "Consider taking a short break.",
    "HIGH":   "Stop driving. Take rest immediately.",
}


def generate_report(
    session_start: float,
    alert_count: int,
    yawn_count: int,
    max_fatigue: float,
    avg_fatigue: float,
    log_path: str,
) -> str:
    """
    Build a session summary, print it to terminal, save to reports/,
    and return the path of the saved report file.
    """
    os.makedirs(REPORTS_DIR, exist_ok=True)

    elapsed   = time.time() - session_start
    dur_min   = int(elapsed // 60)
    dur_sec   = int(elapsed % 60)

    risk           = _risk_level(alert_count, max_fatigue)
    recommendation = _RECOMMENDATIONS[risk]
    now_str        = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    file_ts        = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path    = os.path.join(REPORTS_DIR, f"session_summary_{file_ts}.txt")

    risk_badge = {"LOW": "[ LOW ]", "MEDIUM": "[ MEDIUM ]", "HIGH": "[ HIGH ]"}[risk]

    lines = [
        "=" * 54,
        "  DRIVER DROWSINESS DETECTION — SESSION SUMMARY",
        "=" * 54,
        f"  Date / Time     : {now_str}",
        f"  Session Duration: {dur_min}m {dur_sec:02d}s",
        "-" * 54,
        f"  DROWSY Alerts   : {alert_count}",
        f"  Yawns Detected  : {yawn_count}",
        f"  Max Fatigue     : {int(max_fatigue)}%",
        f"  Avg Fatigue     : {avg_fatigue:.1f}%",
        "-" * 54,
        f"  Risk Level      : {risk_badge}",
        f"  Recommendation  : {recommendation}",
        "-" * 54,
        f"  Log File        : {log_path}",
        "=" * 54,
    ]

    report_text = "\n".join(lines)
    print("\n" + report_text)

    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report_text + "\n")

    print(f"\n[INFO] Report saved to: {report_path}")
    return report_path
