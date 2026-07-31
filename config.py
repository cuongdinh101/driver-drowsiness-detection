# config.py — All tunable thresholds and constants for Driver Drowsiness Detection

# ── Eye Aspect Ratio (EAR) ──────────────────────────────────────────────────
# EAR drops below this value when the eye is considered "closed"
EAR_THRESHOLD = 0.25

# Continuous eye-closure durations used by the state machine. Time-based
# thresholds behave consistently even when camera FPS changes.
EAR_DROWSY_SECONDS = 0.70

# Duration of eye closure before showing WARNING
EAR_WARNING_SECONDS = 0.35

# ── Mouth Aspect Ratio (MAR) ────────────────────────────────────────────────
# MAR rises above this value when the mouth is considered "open / yawning"
MAR_THRESHOLD = 0.30

# Duration of continuous mouth opening required to confirm a yawn
MAR_YAWN_SECONDS = 0.50

# ── MediaPipe FaceMesh settings ─────────────────────────────────────────────
MAX_NUM_FACES = 1
MIN_DETECTION_CONFIDENCE = 0.7
MIN_TRACKING_CONFIDENCE = 0.7
REFINE_LANDMARKS = True          # enables iris / detailed-mouth landmarks

# Stop the session after this many consecutive failed camera reads instead of
# retrying forever when a webcam is disconnected or becomes unavailable.
MAX_CAMERA_READ_FAILURES = 30

# A longer gap means face continuity is unknown (camera lag, sleep/resume, etc.).
# Reset duration timers so the missing interval cannot trigger a false alert.
MAX_TRACKING_GAP_SECONDS = 0.50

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
CALIBRATION_LOWER_PERCENTILE = 10.0  # discard unusually low EAR samples
CALIBRATION_UPPER_PERCENTILE = 90.0  # discard unusually high EAR samples
CALIBRATION_THRESHOLD_MIN = 0.18     # clamp implausibly low thresholds
CALIBRATION_THRESHOLD_MAX = 0.35     # clamp implausibly high thresholds

# ── Fatigue Score ────────────────────────────────────────────────────────────
FATIGUE_DROWSY_RATE  = 15.0   # score increase per second when DROWSY
FATIGUE_WARNING_RATE = 4.5    # score increase per second when WARNING
FATIGUE_DECAY_RATE   = 3.0    # score decrease per second when NORMAL
FATIGUE_YAWN_BONUS   = 8.0    # one-time bonus on yawn leading edge

# ── Logging ──────────────────────────────────────────────────────────────────
LOG_DIR = "logs"
SCREENSHOTS_DIR = "screenshots"

# ── Session Reports ───────────────────────────────────────────────────────────
REPORTS_DIR          = "reports"
RISK_HIGH_ALERTS     = 5    # alert_count >= this → HIGH
RISK_MEDIUM_ALERTS   = 2    # alert_count >= this → MEDIUM
RISK_HIGH_FATIGUE    = 70   # max_fatigue >= this → HIGH
RISK_MEDIUM_FATIGUE  = 40   # max_fatigue >= this → MEDIUM
