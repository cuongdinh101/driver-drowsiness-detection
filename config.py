# config.py — Toàn bộ ngưỡng và hằng số có thể điều chỉnh của hệ thống

# ── Tỷ lệ hình học mắt (EAR) ────────────────────────────────────────────────
# Khi EAR thấp hơn giá trị này, mắt được xem là đang nhắm
EAR_THRESHOLD = 0.25

# Các mốc thời gian nhắm mắt liên tục của máy trạng thái. Sử dụng thời gian
# thực giúp hệ thống hoạt động nhất quán khi FPS camera thay đổi.
EAR_DROWSY_SECONDS = 0.70

# Thời gian nhắm mắt trước khi hiển thị WARNING
EAR_WARNING_SECONDS = 0.35

# ── Tỷ lệ hình học miệng (MAR) ──────────────────────────────────────────────
# Khi MAR vượt giá trị này, miệng được xem là đang mở lớn
MAR_THRESHOLD = 0.30

# Thời gian mở miệng liên tục cần thiết để xác nhận một lần ngáp
MAR_YAWN_SECONDS = 0.50

# ── Cấu hình MediaPipe Face Landmarker ──────────────────────────────────────
MAX_NUM_FACES = 1
MIN_DETECTION_CONFIDENCE = 0.7
MIN_TRACKING_CONFIDENCE = 0.7
REFINE_LANDMARKS = True          # bật các điểm chi tiết quanh mống mắt và miệng
FACE_LANDMARKER_MODEL_PATH = "models/face_landmarker.task"

# Dừng phiên sau số lần đọc camera thất bại liên tiếp này, tránh thử vô hạn khi
# webcam bị ngắt kết nối hoặc không còn khả dụng.
MAX_CAMERA_READ_FAILURES = 30

# Khoảng gián đoạn dài làm mất tính liên tục theo dõi (camera lag, máy ngủ...).
# Đặt lại bộ đo thời gian để khoảng không quan sát không gây cảnh báo sai.
MAX_TRACKING_GAP_SECONDS = 0.50

# ── Chỉ số landmark MediaPipe ────────────────────────────────────────────────
# Mô hình mắt 6 điểm: p1=khóe trái, p2=mí trên trái, p3=mí trên phải,
#                     p4=khóe phải, p5=mí dưới phải, p6=mí dưới trái
RIGHT_EYE_INDICES = [33, 160, 158, 133, 153, 144]
LEFT_EYE_INDICES  = [362, 385, 387, 263, 373, 380]

# Các landmark miệng dùng để tính MAR
#   cặp đứng giữa : 13 (giữa môi trên) / 14 (giữa môi dưới)
#   cặp ngang     : 78 (khóe trái)     / 308 (khóe phải)
#   cặp đứng thêm : 82, 87 (bên trái), 312, 317 (bên phải)
MOUTH_INDICES = [13, 14, 78, 308, 82, 87, 312, 317]

# ── Cảnh báo và âm thanh ─────────────────────────────────────────────────────
ALERT_SOUND_PATH = "sounds/alert.wav"

# ── Hiển thị ─────────────────────────────────────────────────────────────────
# Vị trí và kích thước bảng thông tin (pixel)
PANEL_X      = 10
PANEL_Y      = 10
PANEL_WIDTH  = 260
PANEL_HEIGHT = 216
PANEL_ALPHA  = 0.5          # độ trong suốt của bảng trạng thái

# Các hằng số màu theo thứ tự BGR
COLOR_GREEN  = (0,   255,   0)
COLOR_RED    = (0,     0, 255)
COLOR_ORANGE = (0,   165, 255)
COLOR_YELLOW = (0,   255, 255)
COLOR_WHITE  = (255, 255, 255)
COLOR_BLACK  = (0,     0,   0)

# ── Hiệu chỉnh ngưỡng ────────────────────────────────────────────────────────
CALIBRATION_DURATION    = 5.0   # thời gian thu mẫu EAR khi mắt mở
CALIBRATION_MIN_SAMPLES = 30    # số frame hợp lệ tối thiểu để chấp nhận
CALIBRATION_FACTOR      = 0.75  # ngưỡng động = EAR cơ sở × hệ số
CALIBRATION_LOWER_PERCENTILE = 10.0  # loại các mẫu EAR thấp bất thường
CALIBRATION_UPPER_PERCENTILE = 90.0  # loại các mẫu EAR cao bất thường
CALIBRATION_THRESHOLD_MIN = 0.18     # giới hạn dưới của ngưỡng
CALIBRATION_THRESHOLD_MAX = 0.35     # giới hạn trên của ngưỡng

# ── Điểm mệt mỏi ─────────────────────────────────────────────────────────────
FATIGUE_DROWSY_RATE  = 15.0   # điểm tăng mỗi giây khi DROWSY
FATIGUE_WARNING_RATE = 4.5    # điểm tăng mỗi giây khi WARNING
FATIGUE_DECAY_RATE   = 3.0    # điểm giảm mỗi giây khi NORMAL
FATIGUE_YAWN_BONUS   = 8.0    # điểm cộng một lần khi bắt đầu ngáp

# ── Ghi nhật ký ──────────────────────────────────────────────────────────────
LOG_DIR = "logs"
SCREENSHOTS_DIR = "screenshots"

# ── Báo cáo phiên ─────────────────────────────────────────────────────────────
REPORTS_DIR          = "reports"
RISK_HIGH_ALERTS     = 5    # số cảnh báo từ mức này → HIGH
RISK_MEDIUM_ALERTS   = 2    # số cảnh báo từ mức này → MEDIUM
RISK_HIGH_FATIGUE    = 70   # điểm mệt mỏi tối đa từ mức này → HIGH
RISK_MEDIUM_FATIGUE  = 40   # điểm mệt mỏi tối đa từ mức này → MEDIUM
