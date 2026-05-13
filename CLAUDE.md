# CLAUDE.md — Driver Drowsiness Detection System

## 1. Project Overview

**Tên project:** Driver Drowsiness Detection System
**Tên tiếng Việt:** Hệ thống cảnh báo buồn ngủ khi lái xe bằng thị giác máy tính
**Môn học:** Thị giác máy tính (Computer Vision) — Bài tập lớn

Ứng dụng dùng webcam để phát hiện dấu hiệu buồn ngủ của tài xế theo thời gian thực. Hệ thống theo dõi mắt và miệng qua MediaPipe FaceMesh, cảnh báo khi phát hiện nhắm mắt quá lâu hoặc ngáp, và tính Fatigue Score tích lũy theo thời gian.

---

## 2. Architecture

```
Driver_drowsiness_detection/
├── main.py          — Entry point: OpenCV capture loop, tất cả drawing, keyboard
├── detector.py      — Detector class: MediaPipe FaceMesh, tính EAR và MAR
├── alert.py         — AlertSystem: state machine, pygame sound, fatigue score, đếm alert/yawn
├── logger.py        — DrowsinessLogger: ghi sự kiện ra CSV trong logs/
├── config.py        — Toàn bộ thresholds, landmark indices, màu sắc, đường dẫn
├── requirements.txt — Dependency list (pin mediapipe==0.10.9)
├── sounds/
│   └── alert.wav    — 2 beep ngắn, tạo bằng Python wave module
└── logs/            — Tạo tự động khi chạy, chứa file CSV mỗi session
```

### Luồng xử lý mỗi frame

```
Webcam frame
  → cv2.flip (mirror)
  → Detector.process_frame()
      → MediaPipe FaceMesh (RGB)
      → Tính EAR trái, EAR phải, EAR trung bình
      → Tính MAR
      → Trả về dict: ear, mar, face_detected, pixel coords cho drawing
  → AlertSystem.update(ear, mar, face_detected)
      → Cập nhật eye_counter, mar_counter
      → Cập nhật fatigue_score
      → Trả về state: "NORMAL" | "WARNING" | "DROWSY"
  → DrowsinessLogger.log_event() (edge-triggered, de-bounced)
  → Drawing lên frame (contours, status panel, alert text, FPS)
  → cv2.imshow()
  → Xử lý phím Q / R / C
```

---

## 3. Thuật toán

### 3.1 Eye Aspect Ratio (EAR)

Công thức Soukupová & Čech:

```
EAR = (||p2-p6|| + ||p3-p5||) / (2 * ||p1-p4||)
```

- p1 = left corner, p2 = top-left, p3 = top-right
- p4 = right corner, p5 = bottom-right, p6 = bottom-left
- Khoảng cách tính bằng `np.linalg.norm` (không cần scipy)

MediaPipe landmark indices:
- Right eye: `[33, 160, 158, 133, 153, 144]`
- Left eye:  `[362, 385, 387, 263, 373, 380]`

EAR trung bình = (EAR_trái + EAR_phải) / 2

### 3.2 Mouth Aspect Ratio (MAR)

```
MAR = mean(v1, v2, v3) / horizontal
```

Dùng 3 cặp vertical để tăng độ ổn định:
- v1: landmark 13 (upper lip centre) — 14 (lower lip centre)
- v2: landmark 82 — 87
- v3: landmark 312 — 317
- horizontal: landmark 78 (left corner) — 308 (right corner)

### 3.3 State Machine

```
eye_counter tăng mỗi frame khi EAR < ear_threshold (dynamic sau calibration)
eye_counter reset về 0 khi EAR >= ear_threshold

eye_counter >= EAR_WARNING_FRAMES (10)  → WARNING
eye_counter >= EAR_CONSEC_FRAMES  (20)  → DROWSY
else                                    → NORMAL

mar_counter >= MAR_CONSEC_FRAMES  (15) và MAR > MAR_THRESHOLD (0.6) → yawn_detected = True
```

Khi không phát hiện khuôn mặt: counter decay dần (giảm 1 mỗi frame), không reset ngay.

### 3.4 EAR Calibration

Lúc khởi động, chạy 5 giây calibration:
- Thu thập EAR samples khi mắt mở bình thường
- `dynamic_threshold = avg_open_ear × 0.75`
- Cần tối thiểu 30 samples; nếu thiếu thì fallback về `EAR_THRESHOLD = 0.25`
- Phím C để recalibrate bất kỳ lúc nào

### 3.5 Fatigue Score

```
Mỗi frame:
  DROWSY  → fatigue_score += 0.50   (0→100 sau ~6.7s ở 30fps)
  WARNING → fatigue_score += 0.15
  NORMAL  → fatigue_score -= 0.10   (100→0 sau ~33s)
Yawn leading edge → fatigue_score += 8.0 (một lần)
Clamp: [0.0, 100.0]
```

Màu UI: 0–30 = xanh, 31–60 = cam, 61–100 = đỏ.

---

## 4. Module Details

### config.py — Thresholds & Constants

| Hằng số | Giá trị | Ý nghĩa |
|---------|---------|---------|
| `EAR_THRESHOLD` | 0.25 | EAR fallback mặc định khi calibration thất bại |
| `EAR_WARNING_FRAMES` | 10 | Số frame để vào WARNING |
| `EAR_CONSEC_FRAMES` | 20 | Số frame để vào DROWSY |
| `MAR_THRESHOLD` | 0.6 | MAR trên ngưỡng này = miệng mở |
| `MAR_CONSEC_FRAMES` | 15 | Số frame để xác nhận ngáp |
| `CALIBRATION_DURATION` | 5.0s | Thời gian thu mẫu EAR lúc khởi động |
| `CALIBRATION_MIN_SAMPLES` | 30 | Tối thiểu mẫu hợp lệ để chấp nhận calibration |
| `CALIBRATION_FACTOR` | 0.75 | `dynamic_threshold = avg_open_ear × factor` |
| `FATIGUE_DROWSY_RATE` | 0.50 | Score tăng mỗi frame khi DROWSY |
| `FATIGUE_WARNING_RATE` | 0.15 | Score tăng mỗi frame khi WARNING |
| `FATIGUE_DECAY_RATE` | 0.10 | Score giảm mỗi frame khi NORMAL |
| `FATIGUE_YAWN_BONUS` | 8.0 | Score cộng thêm khi phát hiện ngáp |
| `PANEL_HEIGHT` | 216 | Chiều cao panel UI (7 hàng + footer) |

### detector.py — Detector class

- `__init__()`: Khởi tạo `mp.solutions.face_mesh.FaceMesh` với `refine_landmarks=True`
- `process_frame(frame) -> dict`: Nhận BGR frame, trả về:
  - `ear`, `left_ear`, `right_ear`: float
  - `mar`: float
  - `face_detected`: bool
  - `left_eye_points`, `right_eye_points`, `mouth_points`: list pixel coords
  - `landmarks`: raw MediaPipe landmarks
- `close()`: Giải phóng FaceMesh

### alert.py — AlertSystem class

- `update(ear, mar, face_detected) -> str`: Cập nhật state + fatigue_score, trả về state string
- `reset()`: Reset frame counters + state; giữ nguyên `alert_count`, `yawn_count`, `fatigue_score`
- `reset_all()`: Reset toàn bộ kể cả `alert_count`, `yawn_count`, `fatigue_score`
- Thuộc tính public: `state`, `yawn_detected`, `alert_count`, `yawn_count`, `eye_counter`, `mar_counter`, `fatigue_score`
- `set_threshold(threshold)`: Cập nhật EAR threshold sau calibration
- Sound: `pygame.mixer.Sound`, cooldown 3 giây, graceful fallback nếu thiếu file/pygame

### logger.py — DrowsinessLogger class

- Tự tạo thư mục `logs/` nếu chưa có
- Tên file: `logs/drowsiness_log_YYYYMMDD_HHMMSS.csv`
- CSV columns: `timestamp`, `event_type`, `ear_value`, `mar_value`, `state`, `details`
- Event types: `SESSION_START`, `SESSION_END`, `DROWSY_ALERT`, `YAWN_DETECTED`
- `details` của DROWSY/YAWN bao gồm `fatigue=xx%`
- Log DROWSY được de-bounce: tối đa 1 lần mỗi 60 frame (~2 giây ở 30fps)
- Log yawn chỉ ghi trên leading edge

### main.py — Entry Point

Drawing pipeline:
1. Eye contours: `cv2.polylines` + small circles, xanh khi mở / đỏ khi nhắm
2. Mouth contour: vàng khi ngáp / trắng bình thường
3. Status panel: semi-transparent overlay top-left — STATE / EAR / THR [CAL|DEF] / MAR / ALERTS / YAWNS / FATIGUE / YAWNING DETECTED
4. Alert text: "DROWSY!" blink ~2 Hz, "WARNING" thường
5. FPS counter: top-right
6. Bottom bar: `Q: quit | R: reset | C: recalibrate`

Keyboard (với debounce 0.5s cho R và C):
- `Q` / `q`: thoát, ghi SESSION_END, giải phóng tài nguyên
- `R` / `r`: `reset_all()` — ALERTS, YAWNS, FATIGUE về 0; giữ THR calibration
- `C` / `c`: recalibrate EAR; giữ ALERTS, YAWNS, FATIGUE

---

## 5. Run Commands

### Cài đặt môi trường

```bash
python -m venv venv
source venv/bin/activate          # macOS / Linux
# venv\Scripts\activate           # Windows

pip install -r requirements.txt
```

> **Quan trọng:** `requirements.txt` pin `mediapipe==0.10.9`. Không tự ý upgrade — phiên bản 0.10.10+ đã xóa `mp.solutions` trên macOS.

### Chạy chương trình

```bash
cd /Users/macbook/Driver_drowsiness_detection
python3 main.py
```

5 giây đầu: màn hình calibration (mở mắt bình thường, nhìn thẳng vào camera).
Sau calibration: vào main loop.

### Checklist test nhanh

| Kịch bản | Quan sát |
|----------|---------|
| Nhìn bình thường | STATE: NORMAL, FATIGUE giảm dần |
| Nhắm mắt ~0.5s | STATE: WARNING |
| Nhắm mắt ~1s | STATE: DROWSY, có tiếng beep |
| Ngáp | YAWNS tăng, FATIGUE +8 |
| Bấm R | ALERTS=0, YAWNS=0, FATIGUE=0%; THR giữ nguyên |
| Bấm C | Màn hình calibration lại; ALERTS/YAWNS/FATIGUE giữ nguyên |
| Giữ R lâu | Terminal không spam — debounce 0.5s |
| Bấm Q | Thoát, in session summary, ghi SESSION_END vào CSV |
| Kiểm tra logs/ | File CSV có SESSION_START, DROWSY_ALERT (kèm fatigue=xx%), YAWN_DETECTED, SESSION_END |

---

## 6. Known Warnings (không ảnh hưởng)

- **SDL2 conflict** trên macOS: `objc[...]: Class SDLApplication is implemented in both cv2 and pygame` — bình thường, không crash
- **AVCaptureDeviceTypeContinuityCamera**: macOS camera API warning — không phải lỗi

---

## 7. Currently Implemented Features

- [x] Webcam real-time + mirror effect
- [x] MediaPipe FaceMesh phát hiện khuôn mặt
- [x] EAR (Eye Aspect Ratio) — Soukupová & Čech, 6 landmark/mắt
- [x] MAR (Mouth Aspect Ratio) — 3 cặp vertical landmark
- [x] State machine NORMAL / WARNING / DROWSY
- [x] Yawn detection (leading-edge, de-bounced)
- [x] Âm thanh alert.wav qua pygame, cooldown 3s, graceful fallback
- [x] EAR calibration 5 giây lúc khởi động — `dynamic_threshold = avg × 0.75`
- [x] Phím C: recalibrate bất kỳ lúc nào
- [x] Fatigue Score 0–100 (tích lũy theo DROWSY/WARNING/NORMAL/yawn)
- [x] UI: STATE / EAR / THR [CAL|DEF] / MAR / ALERTS / YAWNS / FATIGUE / FPS
- [x] "DROWSY!" blink + "WARNING" text ở giữa màn hình
- [x] CSV logging per-session với de-bounce + fatigue trong details
- [x] Phím R: reset_all (ALERTS, YAWNS, FATIGUE về 0; giữ THR)
- [x] Phím Q: thoát + ghi SESSION_END
- [x] Keyboard debounce 0.5s cho R và C (không spam)
- [x] Counter decay khi mất khuôn mặt

---

## 8. Project Status

**Core feature: HOÀN THÀNH**

Không thêm feature mới nếu không cần thiết cho bài tập.

### Bước tiếp theo

- [ ] **Test ổn định**: Chạy 10–15 phút liên tục, kiểm tra không crash, FPS ổn định
- [ ] **Viết README.md**: Hướng dẫn cài đặt + chạy cho người mới
- [ ] **Viết báo cáo**: Cơ sở lý thuyết EAR/MAR, mô tả hệ thống, kết quả thực nghiệm
- [ ] **Làm slide thuyết trình**: Tóm tắt thuật toán + demo screenshot/video
- [ ] **Luyện vấn đáp**: Giải thích EAR/MAR, tại sao dùng MediaPipe thay dlib, cách calibration hoạt động

---

## 9. Dependencies

| Package | Version | Mục đích |
|---------|---------|---------|
| `opencv-python` | 4.13.0 | Capture webcam, drawing, hiển thị |
| `mediapipe` | **0.10.9 (pin cứng)** | FaceMesh landmark detection |
| `numpy` | 2.0.2 | Tính toán vector/khoảng cách |
| `pygame` | 2.6.1 | Phát âm thanh cảnh báo |

---

## 10. Coding Rules

- **Không dùng dlib**: Dùng MediaPipe FaceMesh thay thế (nhẹ hơn, không cần compile)
- **Không dùng scipy**: Tính Euclidean distance bằng `np.linalg.norm`
- **Config tập trung**: Mọi threshold và hằng số phải để trong `config.py`, không hardcode ở module khác
- **Graceful fallback**: Tính năng âm thanh (pygame) phải có try/except, không crash nếu thiếu
- **Edge-triggered counting**: alert_count, yawn_count, fatigue yawn bonus chỉ tăng một lần khi bắt đầu event
- **Minimal changes**: Không refactor nếu không cần; không thêm tính năng ngoài yêu cầu
- **BGR convention**: OpenCV dùng BGR, MediaPipe cần RGB — convert đúng chỗ trong `detector.py`
- **Step-by-step workflow**: Explain concept → chỉ file → show snippet → chờ confirm → mới edit

From now on, do not edit files automatically unless I explicitly say "apply this change". I am a beginner in Computer Vision and I want to learn step by step.

For every step:
1. Explain the concept in simple terms.
2. Tell me which file will be changed.
3. Show the code snippet first.
4. Wait for my confirmation before editing.
5. After editing, explain how to run and test that step.

Do not build the whole project at once.
