# alert.py — Hệ thống cảnh báo: máy trạng thái, âm thanh và bộ đếm

import os
import time

from config import (
    EAR_THRESHOLD,
    EAR_DROWSY_SECONDS,
    EAR_WARNING_SECONDS,
    MAR_THRESHOLD,
    MAR_YAWN_SECONDS,
    ALERT_SOUND_PATH,
    FATIGUE_DROWSY_RATE,
    FATIGUE_WARNING_RATE,
    FATIGUE_DECAY_RATE,
    FATIGUE_YAWN_BONUS,
    MAX_TRACKING_GAP_SECONDS,
)

# ── Nạp pygame tùy chọn ──────────────────────────────────────────────────────
# Nạp pygame trễ thay vì ngay khi import mô-đun. Trên macOS, nạp pygame trước
# MediaPipe có thể tạo thêm một SDL bên cạnh OpenCV và làm MediaPipe không tạo
# được định dạng pixel OpenGL. AlertSystem được tạo sau Detector trong main.py,
# nên cách nạp trễ giúp MediaPipe khởi tạo trước mà vẫn giữ cảnh báo âm thanh.
pygame = None
_PYGAME_AVAILABLE = None


def _init_pygame() -> bool:
    """Khởi tạo bộ trộn âm pygame ở lần dùng đầu và ghi nhớ kết quả."""
    global pygame, _PYGAME_AVAILABLE
    if _PYGAME_AVAILABLE is not None:
        return _PYGAME_AVAILABLE
    try:
        import pygame as pygame_module
        pygame_module.mixer.init()
        pygame = pygame_module
        _PYGAME_AVAILABLE = True
    except Exception:
        pygame = None
        _PYGAME_AVAILABLE = False
    return _PYGAME_AVAILABLE


def _load_sound(path: str):
    """
    Thử nạp âm thanh cảnh báo. Trả về đối tượng pygame.mixer.Sound nếu thành
    công; trả về None nếu pygame không khả dụng hoặc thiếu file.
    """
    if not _init_pygame():
        return None
    if not os.path.isfile(path):
        return None
    try:
        return pygame.mixer.Sound(path)
    except Exception:
        return None


class AlertSystem:
    """
    Hệ thống cảnh báo có trạng thái, theo dõi chuỗi frame và trả về một trong
    ba trạng thái: "NORMAL", "WARNING" hoặc "DROWSY".

    Thuộc tính công khai
    --------------------
    state           : trạng thái hiện tại
    yawn_detected   : True khi đang phát hiện một lần ngáp
    alert_count     : tổng số sự kiện DROWSY trong phiên
    yawn_count      : tổng số lần ngáp trong phiên
    eye_counter     : số frame liên tiếp có EAR dưới ngưỡng
    mar_counter     : số frame liên tiếp có MAR trên ngưỡng
    """

    # ── Các hằng số trạng thái ────────────────────────────────────────────────
    STATE_NORMAL  = "NORMAL"
    STATE_WARNING = "WARNING"
    STATE_DROWSY  = "DROWSY"

    def __init__(self, ear_threshold: float = EAR_THRESHOLD):
        self._ear_threshold = ear_threshold   # can be updated after calibration

        self._sound = _load_sound(ALERT_SOUND_PATH)
        self._sound_playing = False
        self._last_sound_time = 0.0

        # Các bộ đếm
        self.eye_counter   = 0
        self.mar_counter   = 0
        self.alert_count   = 0
        self.yawn_count    = 0
        self.fatigue_score = 0.0

        # Cờ và trạng thái suy ra
        self.state          = self.STATE_NORMAL
        self.yawn_detected  = False

        # Lưu trạng thái trước để chỉ đếm sự kiện tại thời điểm bắt đầu
        self._prev_state    = self.STATE_NORMAL
        self._prev_yawn     = False

        # Các mốc thời gian dùng cho phát hiện
        self._eye_closed_since = None
        self._mouth_open_since = None
        self._last_update_time = None

    # ── Giao diện công khai ───────────────────────────────────────────────────

    def update(
        self,
        ear: float,
        mar: float,
        face_detected: bool,
        now: float = None,
    ) -> str:
        """
        Gọi một lần cho mỗi frame với EAR, MAR và cờ phát hiện khuôn mặt.
        ``now`` nhận timestamp đơn điệu để kiểm thử xác định; khi chạy thật có
        thể bỏ qua tham số này.

        Kết quả
        -------
        Một trong ba chuỗi "NORMAL", "WARNING", "DROWSY".
        """
        if now is None:
            now = time.monotonic()
        elapsed = (
            0.0
            if self._last_update_time is None
            else max(0.0, now - self._last_update_time)
        )
        self._last_update_time = now

        if elapsed > MAX_TRACKING_GAP_SECONDS:
            # Mất tính liên tục theo dõi. Đo lại từ đầu thay vì tính khoảng
            # không quan sát được thành thời gian nhắm mắt hoặc ngáp.
            self.eye_counter = 0
            self.mar_counter = 0
            self._eye_closed_since = None
            self._mouth_open_since = None
            self._prev_state = self.STATE_NORMAL
            self._prev_yawn = False
            elapsed = 0.0

        if not face_detected:
            # Không có khuôn mặt: trở về NORMAL, giảm bộ đếm và điểm mệt mỏi.
            # Đặt lại cờ cạnh để các sự kiện tương lai được đếm đúng.
            self._decay_counters()
            self.fatigue_score = max(
                0.0, self.fatigue_score - FATIGUE_DECAY_RATE * elapsed
            )
            self._update_sound(self.STATE_NORMAL)
            self.state         = self.STATE_NORMAL
            self.yawn_detected = False
            self._prev_state   = self.STATE_NORMAL
            self._prev_yawn    = False
            self._eye_closed_since = None
            self._mouth_open_since = None
            return self.state

        # ── Bộ đếm EAR ────────────────────────────────────────────────────────
        if ear < self._ear_threshold:
            self.eye_counter += 1
            if self._eye_closed_since is None:
                self._eye_closed_since = now
        else:
            self.eye_counter = 0
            self._eye_closed_since = None

        # ── Bộ đếm MAR ────────────────────────────────────────────────────────
        if mar > MAR_THRESHOLD:
            self.mar_counter += 1
            if self._mouth_open_since is None:
                self._mouth_open_since = now
        else:
            self.mar_counter = 0
            self._mouth_open_since = None

        eye_closed_duration = (
            0.0
            if self._eye_closed_since is None
            else now - self._eye_closed_since
        )
        mouth_open_duration = (
            0.0
            if self._mouth_open_since is None
            else now - self._mouth_open_since
        )

        # ── Xác định ngáp và đếm tại cạnh bắt đầu ─────────────────────────────
        if mouth_open_duration >= MAR_YAWN_SECONDS:
            self.yawn_detected = True
        else:
            self.yawn_detected = False

        # Chỉ đếm và cảnh báo tại lần đầu vượt điều kiện.
        yawn_started = self.yawn_detected and not self._prev_yawn
        if yawn_started:
            self.yawn_count += 1

        # ── Xác định trạng thái buồn ngủ ──────────────────────────────────────
        if eye_closed_duration >= EAR_DROWSY_SECONDS:
            new_state = self.STATE_DROWSY
        elif eye_closed_duration >= EAR_WARNING_SECONDS:
            new_state = self.STATE_WARNING
        else:
            new_state = self.STATE_NORMAL

        # Chỉ tăng cảnh báo khi chuyển từ NORMAL/WARNING sang DROWSY
        if new_state == self.STATE_DROWSY and self._prev_state != self.STATE_DROWSY:
            self.alert_count += 1

        # ── Cập nhật điểm mệt mỏi ─────────────────────────────────────────────
        if new_state == self.STATE_DROWSY:
            self.fatigue_score = min(
                100.0, self.fatigue_score + FATIGUE_DROWSY_RATE * elapsed
            )
        elif new_state == self.STATE_WARNING:
            self.fatigue_score = min(
                100.0, self.fatigue_score + FATIGUE_WARNING_RATE * elapsed
            )
        else:
            self.fatigue_score = max(
                0.0, self.fatigue_score - FATIGUE_DECAY_RATE * elapsed
            )
        if yawn_started:
            self.fatigue_score = min(100.0, self.fatigue_score + FATIGUE_YAWN_BONUS)

        self._update_sound(new_state, yawn_started=yawn_started)

        # Lưu trạng thái để dùng ở frame tiếp theo
        self._prev_state = new_state
        self._prev_yawn  = self.yawn_detected
        self.state       = new_state

        return self.state

    def reset(self):
        """Đặt lại timer và trạng thái, giữ nguyên số sự kiện tích lũy."""
        self.eye_counter      = 0
        self.mar_counter      = 0
        self.state            = self.STATE_NORMAL
        self.yawn_detected    = False
        self._prev_state      = self.STATE_NORMAL
        self._prev_yawn       = False
        self._last_sound_time = 0.0
        self._eye_closed_since = None
        self._mouth_open_since = None
        self._last_update_time = None
        self._stop_sound()

    def reset_all(self):
        """Đặt lại toàn bộ, bao gồm số cảnh báo và số lần ngáp."""
        self.reset()
        self.alert_count   = 0
        self.yawn_count    = 0
        self.fatigue_score = 0.0

    @property
    def ear_threshold(self) -> float:
        return self._ear_threshold

    def set_threshold(self, threshold: float) -> None:
        """Cập nhật ngưỡng EAR sau khi hiệu chỉnh."""
        self._ear_threshold = threshold

    # ── Các hàm hỗ trợ nội bộ ─────────────────────────────────────────────────

    def _decay_counters(self):
        """Giảm dần bộ đếm khi không phát hiện khuôn mặt."""
        self.eye_counter = max(0, self.eye_counter - 1)
        self.mar_counter = max(0, self.mar_counter - 1)

    _SOUND_COOLDOWN = 3.0   # số giây chờ giữa hai lần phát khi DROWSY

    def _update_sound(self, state: str, yawn_started: bool = False):
        """Phát một lần khi ngáp mới, hoặc lặp có thời gian chờ khi DROWSY."""
        if not _PYGAME_AVAILABLE or self._sound is None:
            return

        if yawn_started:
            try:
                self._sound.stop()
                self._sound.play()
                self._last_sound_time = time.time()
                # Để âm báo phát hết; frame NORMAL tiếp theo không được ngắt nó.
                self._sound_playing = False
            except Exception:
                pass
            return

        if state == self.STATE_DROWSY:
            now = time.time()
            if now - self._last_sound_time >= self._SOUND_COOLDOWN:
                try:
                    self._sound.stop()   # dừng âm thanh cũ nếu vẫn đang phát
                    self._sound.play()   # phát một lần, không lặp vô hạn
                    self._last_sound_time = now
                    self._sound_playing = True
                except Exception:
                    pass
        else:
            self._stop_sound()

    def _stop_sound(self):
        if _PYGAME_AVAILABLE and self._sound is not None and self._sound_playing:
            try:
                self._sound.stop()
            except Exception:
                pass
        self._sound_playing = False
