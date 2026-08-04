# logger.py — Ghi nhật ký CSV cho phiên phát hiện buồn ngủ

import csv
import os
from datetime import datetime

from config import LOG_DIR


class DrowsinessLogger:
    """
    Ghi một file nhật ký riêng cho mỗi phiên vào thư mục logs/.

    Các cột CSV
    -----------
    timestamp   : thời gian theo chuẩn ISO-8601
    event_type  : loại sự kiện
    ear_value   : EAR với bốn chữ số thập phân
    mar_value   : MAR với bốn chữ số thập phân
    state       : trạng thái cảnh báo hiện tại
    details     : nội dung chi tiết tùy chọn
    """
    # Các loại sự kiện được hỗ trợ
    EVENT_SESSION_START = "SESSION_START"
    EVENT_SESSION_END   = "SESSION_END"
    EVENT_DROWSY_ALERT  = "DROWSY_ALERT"
    EVENT_YAWN          = "YAWN_DETECTED"

    _COLUMNS = ["timestamp", "event_type", "ear_value", "mar_value", "state", "details"]

    def __init__(self):
        # Bảo đảm thư mục nhật ký tồn tại
        os.makedirs(LOG_DIR, exist_ok=True)

        # Tạo tên file duy nhất cho phiên hiện tại
        session_ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
        self._path   = os.path.join(LOG_DIR, f"drowsiness_log_{session_ts}.csv")

        # Mở file và ghi hàng tiêu đề
        self._file   = open(self._path, "w", newline="", encoding="utf-8")
        self._writer = csv.DictWriter(self._file, fieldnames=self._COLUMNS)
        self._writer.writeheader()
        self._file.flush()

    # ── Giao diện công khai ───────────────────────────────────────────────────

    def log_event(
        self,
        event_type: str,
        ear: float = 0.0,
        mar: float = 0.0,
        state: str = "",
        details: str = "",
    ) -> None:
        """
        Ghi một dòng sự kiện vào CSV.

        Tham số
        -------
        event_type : một trong các hằng EVENT_*
        ear        : EAR hiện tại
        mar        : MAR hiện tại
        state      : trạng thái cảnh báo hiện tại
        details    : thông tin bổ sung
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
        """Ghi sự kiện bắt đầu phiên."""
        self.log_event(
            event_type=self.EVENT_SESSION_START,
            state="NORMAL",
            details=f"Log file: {self._path}",
        )

    def log_session_end(self, alert_count: int, yawn_count: int) -> None:
        """Ghi sự kiện kết thúc cùng thống kê tích lũy của phiên."""
        self.log_event(
            event_type=self.EVENT_SESSION_END,
            state="",
            details=f"Total drowsy alerts: {alert_count}, Total yawns: {yawn_count}",
        )

    def close(self) -> None:
        """Ghi hết bộ đệm và đóng file."""
        try:
            self._file.flush()
            self._file.close()
        except Exception:
            pass

    # ── Hỗ trợ trình quản lý ngữ cảnh ─────────────────────────────────────────

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False   # không bỏ qua ngoại lệ

    @property
    def log_path(self) -> str:
        """Đường dẫn tuyệt đối của file nhật ký hiện tại."""
        return os.path.abspath(self._path)
