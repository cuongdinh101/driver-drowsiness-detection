# logger.py — CSV event logger for the drowsiness detection session

import csv
import os
from datetime import datetime

from config import LOG_DIR


class DrowsinessLogger:
    """
    Writes a per-session CSV log file to the logs/ directory.

    CSV columns
    -----------
    timestamp   : ISO-8601 datetime string
    event_type  : one of SESSION_START | SESSION_END | DROWSY_ALERT | YAWN_DETECTED
    ear_value   : float (4 decimal places), empty for session boundary events
    mar_value   : float (4 decimal places), empty for session boundary events
    state       : current alert state string
    details     : optional free-text detail
    """

    # Recognised event types
    EVENT_SESSION_START = "SESSION_START"
    EVENT_SESSION_END   = "SESSION_END"
    EVENT_DROWSY_ALERT  = "DROWSY_ALERT"
    EVENT_YAWN          = "YAWN_DETECTED"

    _COLUMNS = ["timestamp", "event_type", "ear_value", "mar_value", "state", "details"]

    def __init__(self):
        # Ensure the log directory exists
        os.makedirs(LOG_DIR, exist_ok=True)

        # Build a unique filename for this session
        session_ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
        self._path   = os.path.join(LOG_DIR, f"drowsiness_log_{session_ts}.csv")

        # Open the file and write the header
        self._file   = open(self._path, "w", newline="", encoding="utf-8")
        self._writer = csv.DictWriter(self._file, fieldnames=self._COLUMNS)
        self._writer.writeheader()
        self._file.flush()

    # ── Public API ────────────────────────────────────────────────────────────

    def log_event(
        self,
        event_type: str,
        ear: float = 0.0,
        mar: float = 0.0,
        state: str = "",
        details: str = "",
    ) -> None:
        """
        Write a single event row to the CSV.

        Parameters
        ----------
        event_type : str   — one of the EVENT_* constants
        ear        : float — current EAR value
        mar        : float — current MAR value
        state      : str   — current alert state
        details    : str   — optional extra info
        """
        row = {
            "timestamp":  datetime.now().isoformat(timespec="milliseconds"),
            "event_type": event_type,
            "ear_value":  f"{ear:.4f}",
            "mar_value":  f"{mar:.4f}",
            "state":      state,
            "details":    details,
        }
        self._writer.writerow(row)
        self._file.flush()

    def log_session_start(self) -> None:
        """Log a SESSION_START event."""
        self.log_event(
            event_type=self.EVENT_SESSION_START,
            state="NORMAL",
            details=f"Log file: {self._path}",
        )

    def log_session_end(self, alert_count: int, yawn_count: int) -> None:
        """Log a SESSION_END event with cumulative session statistics."""
        self.log_event(
            event_type=self.EVENT_SESSION_END,
            state="",
            details=f"Total drowsy alerts: {alert_count}, Total yawns: {yawn_count}",
        )

    def close(self) -> None:
        """Flush and close the underlying file."""
        try:
            self._file.flush()
            self._file.close()
        except Exception:
            pass

    # ── Context manager support ───────────────────────────────────────────────

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False   # do not suppress exceptions

    @property
    def log_path(self) -> str:
        """Absolute path of the current log file."""
        return os.path.abspath(self._path)
