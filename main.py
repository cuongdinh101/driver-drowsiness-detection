# main.py — Điểm bắt đầu của hệ thống phát hiện buồn ngủ
#
# Phím điều khiển
#   q / Q  : thoát
#   r / R  : đặt lại trạng thái và các bộ đếm

import argparse
import os
import sys
import time
from datetime import datetime

# Lưu font cache của Matplotlib/MediaPipe trong dự án có quyền ghi, thay vì thư
# mục Library của macOS có thể không khả dụng trong terminal được quản lý.
os.environ.setdefault(
    "MPLCONFIGDIR",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache", "matplotlib"),
)


def _restart_in_project_venv() -> None:
    """Chạy lại bằng môi trường Python riêng khi người dùng gọi python3."""
    venv_dir = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        ".venv",
    )
    project_python = os.path.join(venv_dir, "bin", "python")
    if not os.path.isfile(project_python):
        return
    if os.path.abspath(sys.prefix) == os.path.abspath(venv_dir):
        return

    print("[INFO] Switching to the project Python environment (.venv)…")
    os.execv(project_python, [project_python, os.path.abspath(__file__), *sys.argv[1:]])


# Chuyển môi trường trước khi import OpenCV/MediaPipe để tránh nạp các gói toàn
# hệ thống không tương thích khi người dùng chạy lệnh python3.
if __name__ == "__main__":
    _restart_in_project_venv()


import cv2
import numpy as np

from config import (
    PANEL_X, PANEL_Y, PANEL_WIDTH, PANEL_HEIGHT, PANEL_ALPHA,
    COLOR_GREEN, COLOR_RED, COLOR_ORANGE, COLOR_YELLOW, COLOR_WHITE, COLOR_BLACK,
    EAR_THRESHOLD,
    CALIBRATION_DURATION, CALIBRATION_MIN_SAMPLES, CALIBRATION_FACTOR,
    CALIBRATION_LOWER_PERCENTILE, CALIBRATION_UPPER_PERCENTILE,
    CALIBRATION_THRESHOLD_MIN, CALIBRATION_THRESHOLD_MAX,
    MAX_CAMERA_READ_FAILURES,
    SCREENSHOTS_DIR,
)
from detector        import Detector
from alert           import AlertSystem
from logger          import DrowsinessLogger
from session_report  import generate_report


# ── Các hàm hỗ trợ vẽ giao diện ───────────────────────────────────────────────

def _pts_to_int32(points) -> np.ndarray:
    """Đổi danh sách điểm [x, y] thành mảng int32 mà OpenCV yêu cầu."""
    arr = np.array([[int(p[0]), int(p[1])] for p in points], dtype=np.int32)
    return arr.reshape((-1, 1, 2))


def draw_eye_contour(frame: np.ndarray, eye_points, color) -> None:
    """Vẽ đường khép kín đi qua sáu landmark của mắt."""
    if len(eye_points) < 2:
        return
    pts = _pts_to_int32(eye_points)
    cv2.polylines(frame, [pts], isClosed=True, color=color, thickness=1,
                  lineType=cv2.LINE_AA)
    for p in eye_points:
        cv2.circle(frame, (int(p[0]), int(p[1])), 2, color, -1, lineType=cv2.LINE_AA)


def draw_mouth_contour(frame: np.ndarray, mouth_points, color) -> None:
    """Vẽ đường khép kín quanh các landmark viền môi."""
    if len(mouth_points) < 2:
        return
    pts = _pts_to_int32(mouth_points)
    cv2.polylines(frame, [pts], isClosed=True, color=color, thickness=1,
                  lineType=cv2.LINE_AA)


def draw_status_panel(
    frame: np.ndarray,
    state: str,
    ear: float,
    mar: float,
    alert_count: int,
    yawn_count: int,
    yawn_detected: bool,
    ear_threshold: float,
    calibrated: bool,
    fatigue_score: float,
) -> None:
    """
    Vẽ bảng trạng thái bán trong suốt ở góc trên trái, gồm trạng thái, EAR,
    ngưỡng, MAR, số cảnh báo và số lần ngáp.
    """
    x, y  = PANEL_X, PANEL_Y
    pw, ph = PANEL_WIDTH, PANEL_HEIGHT

    # Nền đen bán trong suốt
    overlay = frame.copy()
    cv2.rectangle(overlay, (x, y), (x + pw, y + ph), COLOR_BLACK, -1)
    cv2.addWeighted(overlay, PANEL_ALPHA, frame, 1 - PANEL_ALPHA, 0, frame)

    # Màu tương ứng với trạng thái
    state_color = {
        "NORMAL":  COLOR_GREEN,
        "WARNING": COLOR_ORANGE,
        "DROWSY":  COLOR_RED,
    }.get(state, COLOR_WHITE)

    font       = cv2.FONT_HERSHEY_SIMPLEX
    font_small = 0.52
    font_label = 0.44
    lh         = 26   # line height in pixels
    tx         = x + 10
    ty_start   = y + 22

    # Dòng 0 — trạng thái
    cv2.putText(frame, f"STATE : {state}", (tx, ty_start),
                font, font_small, state_color, 2, cv2.LINE_AA)

    # Dòng 1 — EAR
    ear_color = COLOR_RED if ear < ear_threshold else COLOR_GREEN
    cv2.putText(frame, f"EAR*  : {ear:.3f}", (tx, ty_start + lh),
                font, font_label, ear_color, 1, cv2.LINE_AA)

    # Dòng 2 — ngưỡng động hoặc ngưỡng mặc định
    thr_label = "[CAL]" if calibrated else "[DEF]"
    thr_color = COLOR_GREEN if calibrated else COLOR_WHITE
    cv2.putText(frame, f"THR   : {ear_threshold:.3f} {thr_label}", (tx, ty_start + 2 * lh),
                font, font_label, thr_color, 1, cv2.LINE_AA)

    # Dòng 3 — MAR
    mar_color = COLOR_YELLOW if yawn_detected else COLOR_WHITE
    cv2.putText(frame, f"MAR   : {mar:.3f}", (tx, ty_start + 3 * lh),
                font, font_label, mar_color, 1, cv2.LINE_AA)

    # Dòng 4 — số lần cảnh báo
    cv2.putText(frame, f"ALERTS: {alert_count}", (tx, ty_start + 4 * lh),
                font, font_label, COLOR_WHITE, 1, cv2.LINE_AA)

    # Dòng 5 — số lần ngáp
    cv2.putText(frame, f"YAWNS : {yawn_count}", (tx, ty_start + 5 * lh),
                font, font_label, COLOR_WHITE, 1, cv2.LINE_AA)

    # Dòng 6 — điểm mệt mỏi
    fatigue_pct = int(fatigue_score)
    if fatigue_pct <= 30:
        fatigue_color = COLOR_GREEN
    elif fatigue_pct <= 60:
        fatigue_color = COLOR_ORANGE
    else:
        fatigue_color = COLOR_RED
    cv2.putText(frame, f"FATIGUE: {fatigue_pct}%", (tx, ty_start + 6 * lh),
                font, font_label, fatigue_color, 1, cv2.LINE_AA)

    # Đường phân cách
    cv2.line(frame,
             (x, ty_start + 7 * lh - 6),
             (x + pw, ty_start + 7 * lh - 6),
             COLOR_WHITE, 1)

    # Dòng 7 — thông báo ngáp
    if yawn_detected:
        cv2.putText(frame, "YAWNING DETECTED", (tx, ty_start + 7 * lh + 4),
                    font, font_label, COLOR_YELLOW, 1, cv2.LINE_AA)


def draw_alert_text(frame: np.ndarray, state: str, frame_count: int) -> None:
    """
    Vẽ chữ cảnh báo lớn ở giữa khi WARNING hoặc DROWSY.
    Chữ DROWSY nhấp nháy với tần số xấp xỉ 2 Hz.
    """
    h, w = frame.shape[:2]

    if state == "DROWSY":
        # Nhấp nháy: hiện khoảng 15 frame, ẩn khoảng 15 frame ở 30 FPS
        if (frame_count // 15) % 2 == 0:
            text      = "DROWSY!"
            font_size = 2.2
            color     = COLOR_RED
            thickness = 4
            font      = cv2.FONT_HERSHEY_DUPLEX
            (tw, th), _ = cv2.getTextSize(text, font, font_size, thickness)
            tx = (w - tw) // 2
            ty = (h + th) // 2

            # Đổ bóng để chữ dễ đọc
            cv2.putText(frame, text, (tx + 3, ty + 3),
                        font, font_size, COLOR_BLACK, thickness + 2, cv2.LINE_AA)
            cv2.putText(frame, text, (tx, ty),
                        font, font_size, color, thickness, cv2.LINE_AA)

    elif state == "WARNING":
        text      = "WARNING"
        font_size = 1.8
        color     = COLOR_ORANGE
        thickness = 3
        font      = cv2.FONT_HERSHEY_DUPLEX
        (tw, th), _ = cv2.getTextSize(text, font, font_size, thickness)
        tx = (w - tw) // 2
        ty = (h + th) // 2

        cv2.putText(frame, text, (tx + 2, ty + 2),
                    font, font_size, COLOR_BLACK, thickness + 2, cv2.LINE_AA)
        cv2.putText(frame, text, (tx, ty),
                    font, font_size, color, thickness, cv2.LINE_AA)


def draw_bottom_bar(frame: np.ndarray) -> None:
    """Vẽ thanh hướng dẫn bán trong suốt ở cuối khung hình."""
    h, w = frame.shape[:2]
    bar_h = 28
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, h - bar_h), (w, h), COLOR_BLACK, -1)
    cv2.addWeighted(overlay, 0.55, frame, 0.45, 0, frame)

    font = cv2.FONT_HERSHEY_SIMPLEX
    msg  = "Q: quit  |  R: reset  |  C: recalibrate  |  S: screenshot"
    (tw, _), _ = cv2.getTextSize(msg, font, 0.45, 1)
    tx = (w - tw) // 2
    cv2.putText(frame, msg, (tx, h - 8), font, 0.45, COLOR_WHITE, 1, cv2.LINE_AA)


def draw_screenshot_notice(frame: np.ndarray) -> None:
    """Hiển thị xác nhận trực quan sau khi người dùng lưu ảnh."""
    text = "DA LUU ANH VAO THU MUC screenshots"
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.62
    thickness = 2
    (tw, th), _ = cv2.getTextSize(text, font, scale, thickness)
    h, w = frame.shape[:2]
    x = max(10, (w - tw) // 2)
    y = h - 48

    overlay = frame.copy()
    cv2.rectangle(
        overlay,
        (x - 10, y - th - 10),
        (x + tw + 10, y + 8),
        COLOR_BLACK,
        -1,
    )
    cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
    cv2.putText(
        frame, text, (x, y), font, scale, COLOR_GREEN, thickness, cv2.LINE_AA
    )


def draw_no_face_warning(frame: np.ndarray) -> None:
    """Hiển thị thông báo khi không phát hiện khuôn mặt."""
    h, w = frame.shape[:2]
    font = cv2.FONT_HERSHEY_SIMPLEX
    text = "No face detected"
    cv2.putText(frame, text, (w - 210, 30), font, 0.6, COLOR_ORANGE, 2, cv2.LINE_AA)


def draw_fps(frame: np.ndarray, fps: float) -> None:
    """Hiển thị FPS hiện tại ở góc trên phải."""
    h, w = frame.shape[:2]
    text = f"FPS: {fps:.1f}"
    cv2.putText(frame, text, (w - 110, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, COLOR_WHITE, 1, cv2.LINE_AA)


# ── Chụp ảnh minh chứng ──────────────────────────────────────────────────────

def save_screenshot(frame: np.ndarray) -> str:
    """Lưu frame đã chú thích và trả về đường dẫn tuyệt đối."""
    os.makedirs(SCREENSHOTS_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    path = os.path.join(SCREENSHOTS_DIR, f"demo_{timestamp}.png")
    if not cv2.imwrite(path, frame):
        raise OSError(f"OpenCV could not write screenshot: {path}")
    return os.path.abspath(path)


# ── Hiệu chỉnh ngưỡng ────────────────────────────────────────────────────────

def calculate_calibrated_threshold(ear_samples) -> tuple:
    """
    Trả về bộ (ngưỡng, EAR cơ sở, số mẫu sạch).

    Loại phần đuôi thấp và cao trước khi lấy trung vị, giúp hiệu chỉnh ít bị
    ảnh hưởng bởi chớp mắt, dao động theo dõi và ngoại lai ngắn hạn.
    """
    samples = np.asarray(ear_samples, dtype=np.float64)
    samples = samples[np.isfinite(samples)]
    if samples.size == 0:
        return EAR_THRESHOLD, 0.0, 0

    lower = np.percentile(samples, CALIBRATION_LOWER_PERCENTILE)
    upper = np.percentile(samples, CALIBRATION_UPPER_PERCENTILE)
    clean_samples = samples[(samples >= lower) & (samples <= upper)]
    if clean_samples.size == 0:
        return EAR_THRESHOLD, 0.0, 0

    baseline_ear = float(np.median(clean_samples))
    threshold = float(np.clip(
        baseline_ear * CALIBRATION_FACTOR,
        CALIBRATION_THRESHOLD_MIN,
        CALIBRATION_THRESHOLD_MAX,
    ))
    return round(threshold, 4), baseline_ear, int(clean_samples.size)


def run_calibration(cap: cv2.VideoCapture, detector):
    """
    Hiển thị màn hình hiệu chỉnh, thu mẫu EAR khi mắt mở và trả về bộ
    (ngưỡng, EAR cơ sở, số mẫu, trạng thái hiệu chỉnh). Trả về None khi người
    dùng nhấn Q. Dùng ngưỡng mặc định nếu không thu đủ mẫu.
    """
    ear_samples = []
    start_time  = time.time()

    while True:
        elapsed   = time.time() - start_time
        remaining = CALIBRATION_DURATION - elapsed
        if remaining <= 0:
            break

        ret, frame = cap.read()
        if not ret:
            continue
        frame = cv2.flip(frame, 1)

        result = detector.process_frame(frame)
        closure_ear = result.get("closure_ear", result["ear"])
        if result["face_detected"] and closure_ear > 0.1:
            ear_samples.append(closure_ear)
            draw_eye_contour(frame, result["left_eye_points"],  COLOR_GREEN)
            draw_eye_contour(frame, result["right_eye_points"], COLOR_GREEN)

        h, w = frame.shape[:2]
        font = cv2.FONT_HERSHEY_SIMPLEX

        # Dải thông báo bán trong suốt ở phía trên
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, 95), COLOR_BLACK, -1)
        cv2.addWeighted(overlay, 0.65, frame, 0.35, 0, frame)

        cv2.putText(frame, "HIEU CHINH: Hay mo mat binh thuong",
                    (10, 30), font, 0.65, COLOR_YELLOW, 2, cv2.LINE_AA)
        cv2.putText(frame, f"Con lai: {remaining:.1f}s   Mau hop le: {len(ear_samples)}/{CALIBRATION_MIN_SAMPLES}",
                    (10, 65), font, 0.58, COLOR_WHITE, 1, cv2.LINE_AA)

        if result["face_detected"]:
            cv2.putText(frame, f"EAR*: {closure_ear:.3f}",
                        (w - 155, 30), font, 0.65, COLOR_GREEN, 2, cv2.LINE_AA)
        else:
            cv2.putText(frame, "No face",
                        (w - 110, 30), font, 0.6, COLOR_RED, 2, cv2.LINE_AA)

        draw_bottom_bar(frame)
        cv2.imshow("Driver Drowsiness Detection", frame)
        if cv2.waitKey(1) & 0xFF in (ord("q"), ord("Q")):
            return None

    if len(ear_samples) >= CALIBRATION_MIN_SAMPLES:
        threshold, baseline_ear, _ = calculate_calibrated_threshold(ear_samples)
        return threshold, baseline_ear, len(ear_samples), True
    else:
        return EAR_THRESHOLD, 0.0, len(ear_samples), False


# ── Chương trình chính ────────────────────────────────────────────────────────

def _non_negative_camera_id(value: str) -> int:
    camera_id = int(value)
    if camera_id < 0:
        raise argparse.ArgumentTypeError("camera ID must be zero or greater")
    return camera_id


def _ear_threshold_value(value: str) -> float:
    threshold = float(value)
    if not 0.0 < threshold < 1.0:
        raise argparse.ArgumentTypeError("EAR threshold must be between 0 and 1")
    return threshold


def parse_args(argv=None):
    """Đọc và kiểm tra các tham số dòng lệnh."""
    parser = argparse.ArgumentParser(
        description="Real-time driver drowsiness detection",
    )
    parser.add_argument(
        "--camera",
        type=_non_negative_camera_id,
        default=0,
        metavar="ID",
        help="camera device ID (default: 0)",
    )
    parser.add_argument(
        "--skip-calibration",
        action="store_true",
        help="start immediately with the default EAR threshold",
    )
    parser.add_argument(
        "--ear-threshold",
        type=_ear_threshold_value,
        metavar="VALUE",
        help="use a manual EAR threshold and skip calibration",
    )
    parser.add_argument(
        "--auto-screenshot",
        action="store_true",
        help="save an annotated screenshot when a DROWSY event starts",
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)

    print("=" * 60)
    print("  Driver Drowsiness Detection System")
    print("  Press Q to quit | Press R to reset | Press C to recalibrate")
    print("=" * 60)

    # Khởi tạo các hệ thống con
    detector = Detector()
    alert    = AlertSystem()   # default threshold; updated after calibration
    logger   = DrowsinessLogger()

    logger.log_session_start()
    print(f"  Log file: {logger.log_path}")
    print()

    # Mở webcam
    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        print(f"[ERROR] Cannot open webcam (device {args.camera}). Exiting.")
        logger.log_session_end(alert.alert_count, alert.yawn_count)
        logger.close()
        detector.close()
        sys.exit(1)

    # Thiết lập độ phân giải phù hợp
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    # ── Giai đoạn hiệu chỉnh ──────────────────────────────────────────────────
    if args.ear_threshold is not None:
        ear_threshold = args.ear_threshold
        calibrated = False
        print(f"  Using manual EAR threshold: {ear_threshold:.4f}")
    elif args.skip_calibration:
        ear_threshold = EAR_THRESHOLD
        calibrated = False
        print(f"  Calibration skipped. Using default EAR threshold: {ear_threshold:.4f}")
    else:
        print("  Starting calibration — please look at the camera with eyes open.")
        calibration_result = run_calibration(cap, detector)
        if calibration_result is None:
            print("[INFO] Calibration cancelled. Exiting…")
            logger.log_session_end(alert.alert_count, alert.yawn_count)
            logger.close()
            detector.close()
            cap.release()
            cv2.destroyAllWindows()
            print("[INFO] Done.")
            return

        ear_threshold, baseline_ear, n_cal, calibrated = calibration_result
        if calibrated:
            print(f"  Calibration OK:  baseline_ear={baseline_ear:.4f}  threshold={ear_threshold:.4f}  samples={n_cal}")
        else:
            print(f"  Calibration skipped ({n_cal}/{CALIBRATION_MIN_SAMPLES} samples). Using default EAR_THRESHOLD={EAR_THRESHOLD}.")

    alert.set_threshold(ear_threshold)

    frame_count  = 0
    fps          = 0.0
    fps_timer    = time.time()
    fps_interval = 30   # recalculate FPS every N frames

    # Chống ghi lặp cùng một sự kiện ở mọi frame
    _last_state        = "NORMAL"
    _last_yawn         = False
    _drowsy_log_frames = 0   # frames since last DROWSY log
    DROWSY_LOG_INTERVAL = 60  # re-log DROWSY every ~2 s at 30 fps

    _KEY_COOLDOWN = 0.5   # seconds between repeated R / C / S keypresses
    _last_r_time  = 0.0
    _last_c_time  = 0.0
    _last_s_time  = 0.0
    screenshot_notice_until = 0.0

    session_start   = time.time()
    max_fatigue     = 0.0
    _fatigue_sum    = 0.0
    _fatigue_frames = 0
    camera_read_failures = 0

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                camera_read_failures += 1
                if camera_read_failures >= MAX_CAMERA_READ_FAILURES:
                    print(
                        "[ERROR] Camera frame reading failed "
                        f"{camera_read_failures} consecutive times. Ending session."
                    )
                    break
                print(
                    "[WARNING] Failed to read frame "
                    f"({camera_read_failures}/{MAX_CAMERA_READ_FAILURES}). Retrying…"
                )
                time.sleep(0.05)
                continue
            camera_read_failures = 0

            # Lật gương để người dùng quan sát tự nhiên hơn
            frame = cv2.flip(frame, 1)

            # ── Phát hiện ─────────────────────────────────────────────────────
            result = detector.process_frame(frame)
            closure_ear = result.get("closure_ear", result["ear"])
            state = alert.update(
                closure_ear,
                result["mar"],
                result["face_detected"],
            )

            ear           = closure_ear
            mar           = result["mar"]
            face_detected = result["face_detected"]

            # Theo dõi thống kê điểm mệt mỏi để tạo báo cáo cuối phiên
            if alert.fatigue_score > max_fatigue:
                max_fatigue = alert.fatigue_score
            _fatigue_sum    += alert.fatigue_score
            _fatigue_frames += 1

            # ── Ghi nhật ký theo thời điểm bắt đầu sự kiện ────────────────────
            drowsy_started = (
                state == "DROWSY" and _last_state != "DROWSY"
            )
            if state == "DROWSY":
                _drowsy_log_frames += 1
                if drowsy_started or _drowsy_log_frames >= DROWSY_LOG_INTERVAL:
                    logger.log_event(
                        event_type=logger.EVENT_DROWSY_ALERT,
                        ear=ear, mar=mar, state=state,
                        details=f"Alert #{alert.alert_count}  fatigue={int(alert.fatigue_score)}%",
                    )
                    _drowsy_log_frames = 0
            else:
                _drowsy_log_frames = 0

            if alert.yawn_detected and not _last_yawn:
                logger.log_event(
                    event_type=logger.EVENT_YAWN,
                    ear=ear, mar=mar, state=state,
                    details=f"Yawn #{alert.yawn_count}  fatigue={int(alert.fatigue_score)}%",
                )

            _last_state = state
            _last_yawn  = alert.yawn_detected

            # ── Vẽ giao diện ──────────────────────────────────────────────────
            # Đường bao mắt
            if face_detected:
                eye_color = COLOR_RED if ear < ear_threshold else COLOR_GREEN
                draw_eye_contour(frame, result["left_eye_points"],  eye_color)
                draw_eye_contour(frame, result["right_eye_points"], eye_color)

                mouth_color = COLOR_YELLOW if alert.yawn_detected else COLOR_WHITE
                draw_mouth_contour(frame, result["mouth_points"], mouth_color)
            else:
                draw_no_face_warning(frame)

            # Bảng trạng thái luôn hiển thị
            draw_status_panel(
                frame,
                state         = state,
                ear           = ear,
                mar           = mar,
                alert_count   = alert.alert_count,
                yawn_count    = alert.yawn_count,
                yawn_detected = alert.yawn_detected,
                ear_threshold = ear_threshold,
                calibrated    = calibrated,
                fatigue_score = alert.fatigue_score,
            )

            # Chữ cảnh báo ở giữa màn hình
            draw_alert_text(frame, state, frame_count)

            # Bộ đếm FPS
            frame_count += 1
            if frame_count % fps_interval == 0:
                elapsed  = time.time() - fps_timer
                fps      = fps_interval / elapsed if elapsed > 0 else 0.0
                fps_timer = time.time()
            draw_fps(frame, fps)

            # Thanh hướng dẫn phía dưới
            draw_bottom_bar(frame)
            if time.time() < screenshot_notice_until:
                draw_screenshot_notice(frame)

            # Có thể lưu ảnh minh chứng khi vừa chuyển sang DROWSY. Tính năng
            # này cần được bật vì ảnh có thể chứa dữ liệu nhận diện cá nhân.
            if args.auto_screenshot and drowsy_started:
                try:
                    screenshot_path = save_screenshot(frame)
                    print(f"[INFO] Automatic DROWSY screenshot saved: {screenshot_path}")
                except OSError as exc:
                    print(f"[ERROR] {exc}")

            # ── Hiển thị ──────────────────────────────────────────────────────
            cv2.imshow("Driver Drowsiness Detection", frame)

            # ── Xử lý bàn phím ────────────────────────────────────────────────
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), ord("Q")):
                print("\n[INFO] Quit key pressed. Exiting…")
                break
            elif key in (ord("r"), ord("R")):
                _now = time.time()
                if _now - _last_r_time >= _KEY_COOLDOWN:
                    _last_r_time = _now
                    alert.reset_all()
                    print("[INFO] Counters reset.")
            elif key in (ord("c"), ord("C")):
                _now = time.time()
                if _now - _last_c_time >= _KEY_COOLDOWN:
                    _last_c_time = _now
                    print("[INFO] Recalibrating…")
                    calibration_result = run_calibration(cap, detector)
                    if calibration_result is None:
                        print("[INFO] Recalibration cancelled.")
                        break
                    new_threshold, baseline_ear, n_cal, new_calibrated = calibration_result
                    if new_calibrated:
                        ear_threshold = new_threshold
                        calibrated = True
                        alert.set_threshold(ear_threshold)
                        alert.reset()
                        print(f"[INFO] Recalibrated: baseline_ear={baseline_ear:.4f}  threshold={ear_threshold:.4f}  samples={n_cal}")
                    else:
                        print(f"[INFO] Recalibration failed ({n_cal} samples). Keeping threshold={ear_threshold:.4f}.")
            elif key in (ord("s"), ord("S")):
                _now = time.time()
                if _now - _last_s_time >= _KEY_COOLDOWN:
                    _last_s_time = _now
                    try:
                        screenshot_path = save_screenshot(frame)
                        screenshot_notice_until = time.time() + 2.0
                        print(f"[INFO] Screenshot saved: {screenshot_path}")
                    except OSError as exc:
                        print(f"[ERROR] {exc}")

    except KeyboardInterrupt:
        print("\n[INFO] Interrupted by user.")

    finally:
        # ── Báo cáo phiên ─────────────────────────────────────────────────────
        avg_fatigue = _fatigue_sum / _fatigue_frames if _fatigue_frames > 0 else 0.0
        generate_report(
            session_start = session_start,
            alert_count   = alert.alert_count,
            yawn_count    = alert.yawn_count,
            max_fatigue   = max_fatigue,
            avg_fatigue   = avg_fatigue,
            log_path      = logger.log_path,
        )

        # ── Giải phóng tài nguyên ─────────────────────────────────────────────
        logger.log_session_end(alert.alert_count, alert.yawn_count)
        logger.close()
        detector.close()
        cap.release()
        cv2.destroyAllWindows()
        print("[INFO] Done.")


if __name__ == "__main__":
    main()
