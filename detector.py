# detector.py — Core detection logic: EAR, MAR, MediaPipe FaceMesh

import numpy as np
import mediapipe as mp
import cv2

from config import (
    MAX_NUM_FACES,
    MIN_DETECTION_CONFIDENCE,
    MIN_TRACKING_CONFIDENCE,
    REFINE_LANDMARKS,
    RIGHT_EYE_INDICES,
    LEFT_EYE_INDICES,
    MOUTH_INDICES,
)


def _euclidean(p1: np.ndarray, p2: np.ndarray) -> float:
    """Compute Euclidean distance between two 2-D points."""
    return float(np.linalg.norm(p1 - p2))


def _compute_ear(eye_points: np.ndarray) -> float:
    """
    Compute Eye Aspect Ratio using the Soukupova & Cech formula.

    eye_points shape: (6, 2)  → [p1, p2, p3, p4, p5, p6]
        p1 = left corner
        p2 = top-left
        p3 = top-right
        p4 = right corner
        p5 = bottom-right
        p6 = bottom-left

    EAR = (||p2-p6|| + ||p3-p5||) / (2 * ||p1-p4||)
    """
    p1, p2, p3, p4, p5, p6 = eye_points

    vertical_1 = _euclidean(p2, p6)
    vertical_2 = _euclidean(p3, p5)
    horizontal  = _euclidean(p1, p4)

    if horizontal < 1e-6:
        return 0.0

    ear = (vertical_1 + vertical_2) / (2.0 * horizontal)
    return ear


def _compute_mar(mouth_points: dict) -> float:
    """
    Compute Mouth Aspect Ratio.

    Uses multiple vertical landmark pairs for robustness:
        vertical pairs  : (13, 14), (82, 87), (312, 317)
        horizontal pair : (78, 308)

    MAR = mean(vertical distances) / horizontal distance
    """
    # mouth_points is a dict: landmark_index -> np.ndarray([x, y])
    top_centre    = mouth_points[13]
    bot_centre    = mouth_points[14]
    left_corner   = mouth_points[78]
    right_corner  = mouth_points[308]
    top_left      = mouth_points[82]
    bot_left      = mouth_points[87]
    top_right     = mouth_points[312]
    bot_right     = mouth_points[317]

    v1 = _euclidean(top_centre,  bot_centre)
    v2 = _euclidean(top_left,    bot_left)
    v3 = _euclidean(top_right,   bot_right)
    h  = _euclidean(left_corner, right_corner)

    if h < 1e-6:
        return 0.0

    mar = (v1 + v2 + v3) / (3.0 * h)
    return mar


def _compute_closure_ear(left_ear: float, right_ear: float) -> float:
    """Return the eye metric used for safety decisions."""
    return min(left_ear, right_ear)


class Detector:
    """
    Wraps MediaPipe FaceMesh and exposes a single `process_frame` method
    that returns all detection metrics needed by the alert system and UI.
    """

    def __init__(self):
        self._mp_face_mesh = mp.solutions.face_mesh
        self._face_mesh = self._mp_face_mesh.FaceMesh(
            max_num_faces=MAX_NUM_FACES,
            refine_landmarks=REFINE_LANDMARKS,
            min_detection_confidence=MIN_DETECTION_CONFIDENCE,
            min_tracking_confidence=MIN_TRACKING_CONFIDENCE,
        )

    def _landmark_to_pixel(
        self, landmark, width: int, height: int
    ) -> np.ndarray:
        """Convert a normalised MediaPipe landmark to pixel coordinates."""
        x = int(landmark.x * width)
        y = int(landmark.y * height)
        return np.array([x, y], dtype=np.float32)

    def process_frame(self, frame: np.ndarray) -> dict:
        """
        Run face-mesh detection on *frame* (BGR, as returned by OpenCV).

        Returns a dict with keys:
            left_ear        float  — EAR for the left eye
            right_ear       float  — EAR for the right eye
            ear             float  — average EAR
            closure_ear     float  — lower EAR; used for safety detection
            mar             float  — Mouth Aspect Ratio
            face_detected   bool
            landmarks       list   — raw MediaPipe NormalizedLandmark objects
            left_eye_points  list of np.ndarray  — pixel coords (6 points)
            right_eye_points list of np.ndarray  — pixel coords (6 points)
            mouth_points     list of np.ndarray  — pixel coords (convex hull)
        """
        h, w = frame.shape[:2]

        # MediaPipe expects RGB
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        results = self._face_mesh.process(rgb)
        rgb.flags.writeable = True

        default = dict(
            left_ear=0.0,
            right_ear=0.0,
            ear=0.0,
            closure_ear=0.0,
            mar=0.0,
            face_detected=False,
            landmarks=[],
            left_eye_points=[],
            right_eye_points=[],
            mouth_points=[],
        )

        if not results.multi_face_landmarks:
            return default

        # Use the first detected face only
        face_landmarks = results.multi_face_landmarks[0]
        lm = face_landmarks.landmark  # list of NormalizedLandmark

        # ── Eye points ────────────────────────────────────────────────────────
        right_eye_pts = np.array(
            [self._landmark_to_pixel(lm[i], w, h) for i in RIGHT_EYE_INDICES]
        )
        left_eye_pts = np.array(
            [self._landmark_to_pixel(lm[i], w, h) for i in LEFT_EYE_INDICES]
        )

        right_ear = _compute_ear(right_eye_pts)
        left_ear  = _compute_ear(left_eye_pts)
        avg_ear   = (right_ear + left_ear) / 2.0
        # Use the more-closed eye for safety detection. The average remains
        # available for diagnostics, while closure_ear catches sustained
        # unilateral eye closure that averaging can hide.
        closure_ear = _compute_closure_ear(left_ear, right_ear)

        # ── Mouth points ──────────────────────────────────────────────────────
        mouth_dict = {
            idx: self._landmark_to_pixel(lm[idx], w, h)
            for idx in MOUTH_INDICES
        }
        mar = _compute_mar(mouth_dict)

        # Ordered mouth contour points for drawing (outer lip outline)
        # We use a broader set of indices for a nicer visual contour
        outer_lip_indices = [
            61, 185, 40, 39, 37, 0, 267, 269, 270, 409,
            291, 375, 321, 405, 314, 17, 84, 181, 91, 146,
        ]
        mouth_contour = [
            self._landmark_to_pixel(lm[i], w, h) for i in outer_lip_indices
        ]

        return dict(
            left_ear=left_ear,
            right_ear=right_ear,
            ear=avg_ear,
            closure_ear=closure_ear,
            mar=mar,
            face_detected=True,
            landmarks=lm,
            left_eye_points=list(left_eye_pts),
            right_eye_points=list(right_eye_pts),
            mouth_points=mouth_contour,
        )

    def close(self):
        """Release MediaPipe resources."""
        self._face_mesh.close()
