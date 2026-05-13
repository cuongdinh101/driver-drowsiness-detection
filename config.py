# config.py — All tunable thresholds and constants for Driver Drowsiness Detection

# ── Eye Aspect Ratio (EAR) ──────────────────────────────────────────────────
# EAR drops below this value when the eye is considered "closed"
EAR_THRESHOLD = 0.25

# Number of consecutive frames with EAR < threshold to trigger DROWSY alert
EAR_CONSEC_FRAMES = 20

# Number of consecutive frames with EAR < threshold to trigger WARNING
EAR_WARNING_FRAMES = 10

# ── Mouth Aspect Ratio (MAR) ────────────────────────────────────────────────
# MAR rises above this value when the mouth is considered "open / yawning"
MAR_THRESHOLD = 0.6

# Number of consecutive frames with MAR > threshold to confirm a yawn
MAR_CONSEC_FRAMES = 15

# ── MediaPipe FaceMesh settings ─────────────────────────────────────────────
MAX_NUM_FACES = 1
MIN_DETECTION_CONFIDENCE = 0.7
MIN_TRACKING_CONFIDENCE = 0.7
REFINE_LANDMARKS = True          # enables iris / detailed-mouth landmarks

# ── MediaPipe landmark indices ───────────────────────────────────────────────
# 6-point eye model: p1=left-corner, p2=top-left, p3=top-right,
#                    p4=right-corner, p5=bottom-right, p6=bottom-left
RIGHT_EYE_INDICES = [33, 160, 158, 133, 153, 144]
LEFT_EYE_INDICES  = [362, 385, 387, 263, 373, 380]

# Mouth landmarks used for MAR
#   vertical pair  : 13 (upper lip centre) / 14 (lower lip centre)
#   horizontal pair: 78 (left corner)     / 308 (right corner)
#   extra vertical : 82, 87 (upper), 312, 317 (lower)
MOUTH_INDICES = [13, 14, 78, 308, 82, 87, 312, 317]

# ── Alert / sound ────────────────────────────────────────────────────────────
ALERT_SOUND_PATH = "sounds/alert.wav"

# ── Display ──────────────────────────────────────────────────────────────────
# Overlay panel position and size (pixels)
PANEL_X      = 10
PANEL_Y      = 10
PANEL_WIDTH  = 260
PANEL_HEIGHT = 216
PANEL_ALPHA  = 0.5          # transparency of the semi-transparent status panel

# Colour constants  (BGR)
COLOR_GREEN  = (0,   255,   0)
COLOR_RED    = (0,     0, 255)
COLOR_ORANGE = (0,   165, 255)
COLOR_YELLOW = (0,   255, 255)
COLOR_WHITE  = (255, 255, 255)
COLOR_BLACK  = (0,     0,   0)

# ── Calibration ──────────────────────────────────────────────────────────────
CALIBRATION_DURATION    = 5.0   # seconds to collect open-eye EAR samples
CALIBRATION_MIN_SAMPLES = 30    # minimum valid frames to accept calibration
CALIBRATION_FACTOR      = 0.75  # dynamic_threshold = avg_open_ear * factor

# ── Fatigue Score ────────────────────────────────────────────────────────────
FATIGUE_DROWSY_RATE  = 0.50   # score increase per frame when DROWSY
FATIGUE_WARNING_RATE = 0.15   # score increase per frame when WARNING
FATIGUE_DECAY_RATE   = 0.10   # score decrease per frame when NORMAL
FATIGUE_YAWN_BONUS   = 8.0    # one-time bonus on yawn leading edge

# ── Logging ──────────────────────────────────────────────────────────────────
LOG_DIR = "logs"

# ── Session Reports ───────────────────────────────────────────────────────────
REPORTS_DIR          = "reports"
RISK_HIGH_ALERTS     = 5    # alert_count >= this → HIGH
RISK_MEDIUM_ALERTS   = 2    # alert_count >= this → MEDIUM
RISK_HIGH_FATIGUE    = 70   # max_fatigue >= this → HIGH
RISK_MEDIUM_FATIGUE  = 40   # max_fatigue >= this → MEDIUM
