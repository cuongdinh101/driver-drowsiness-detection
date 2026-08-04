# detector.py — Thuật toán phát hiện cốt lõi: EAR, MAR và MediaPipe

import os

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
    FACE_LANDMARKER_MODEL_PATH,
)


def _euclidean(p1: np.ndarray, p2: np.ndarray) -> float:
    """Tính khoảng cách Euclid giữa hai điểm trong ảnh hai chiều."""
    return float(np.linalg.norm(p1 - p2))


def _compute_ear(eye_points: np.ndarray) -> float:
    """
    Tính tỷ lệ hình học mắt EAR theo công thức Soukupová và Čech.

    Kích thước eye_points: (6, 2) → [p1, p2, p3, p4, p5, p6]
        p1 = khóe trái
        p2 = mí trên trái
        p3 = mí trên phải
        p4 = khóe phải
        p5 = mí dưới phải
        p6 = mí dưới trái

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
    Tính tỷ lệ hình học miệng MAR.

    Sử dụng nhiều cặp landmark theo chiều dọc để tăng độ ổn định:
        cặp đứng  : (13, 14), (82, 87), (312, 317)
        cặp ngang : (78, 308)

    MAR = mean(vertical distances) / horizontal distance
    """
    # mouth_points là ánh xạ: chỉ số landmark → np.ndarray([x, y])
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
    """Trả về chỉ số EAR dùng để đưa ra quyết định cảnh báo."""
    return min(left_ear, right_ear)


class Detector:
    """
    Bao bọc MediaPipe Face Landmarker và cung cấp phương thức `process_frame`
    trả về toàn bộ chỉ số cần thiết cho cảnh báo và giao diện.
    """

    def __init__(self):
        # API FaceMesh cũ yêu cầu ngữ cảnh NSOpenGL trên macOS và có thể dừng
        # ngay với lỗi "Could not create an NSOpenGLPixelFormat". MediaPipe
        # Tasks cho phép chọn CPU rõ ràng để tránh phụ thuộc GPU này.
        model_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            FACE_LANDMARKER_MODEL_PATH,
        )
        if not os.path.isfile(model_path):
            raise FileNotFoundError(
                f"Face Landmarker model not found: {model_path}"
            )

        base_options = mp.tasks.BaseOptions(
            model_asset_path=model_path,
            delegate=mp.tasks.BaseOptions.Delegate.CPU,
        )
        options = mp.tasks.vision.FaceLandmarkerOptions(
            base_options=base_options,
            running_mode=mp.tasks.vision.RunningMode.IMAGE,
            num_faces=MAX_NUM_FACES,
            min_face_detection_confidence=MIN_DETECTION_CONFIDENCE,
            min_face_presence_confidence=MIN_DETECTION_CONFIDENCE,
            min_tracking_confidence=MIN_TRACKING_CONFIDENCE,
            output_face_blendshapes=False,
            output_facial_transformation_matrixes=False,
        )
        self._face_landmarker = mp.tasks.vision.FaceLandmarker.create_from_options(
            options
        )

    def _landmark_to_pixel(
        self, landmark, width: int, height: int
    ) -> np.ndarray:
        """Chuyển landmark chuẩn hóa của MediaPipe sang tọa độ pixel."""
        x = int(landmark.x * width)
        y = int(landmark.y * height)
        return np.array([x, y], dtype=np.float32)

    def process_frame(self, frame: np.ndarray) -> dict:
        """
        Phát hiện landmark khuôn mặt trên *frame* BGR do OpenCV cung cấp.

        Kết quả là dictionary với các khóa:
            left_ear         — EAR mắt trái
            right_ear        — EAR mắt phải
            ear              — EAR trung bình
            closure_ear      — EAR nhỏ hơn dùng cho cảnh báo
            mar              — tỷ lệ hình học miệng
            face_detected    — có phát hiện khuôn mặt hay không
            landmarks        — các landmark MediaPipe ban đầu
            left_eye_points  — sáu tọa độ pixel mắt trái
            right_eye_points — sáu tọa độ pixel mắt phải
            mouth_points     — các tọa độ pixel đường bao miệng
        """
        h, w = frame.shape[:2]

        # MediaPipe nhận ảnh theo thứ tự màu RGB.
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb = np.ascontiguousarray(rgb)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        results = self._face_landmarker.detect(mp_image)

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

        if not results.face_landmarks:
            return default

        # Chỉ sử dụng khuôn mặt đầu tiên được phát hiện
        lm = results.face_landmarks[0]

        # ── Các điểm mắt ─────────────────────────────────────────────────────
        right_eye_pts = np.array(
            [self._landmark_to_pixel(lm[i], w, h) for i in RIGHT_EYE_INDICES]
        )
        left_eye_pts = np.array(
            [self._landmark_to_pixel(lm[i], w, h) for i in LEFT_EYE_INDICES]
        )

        right_ear = _compute_ear(right_eye_pts)
        left_ear  = _compute_ear(left_eye_pts)
        avg_ear   = (right_ear + left_ear) / 2.0
        # Ưu tiên mắt nhắm hơn cho quyết định an toàn. EAR trung bình vẫn được
        # giữ để quan sát, còn closure_ear phát hiện một mắt nhắm kéo dài mà
        # phép lấy trung bình có thể che bớt.
        closure_ear = _compute_closure_ear(left_ear, right_ear)

        # ── Các điểm miệng ───────────────────────────────────────────────────
        mouth_dict = {
            idx: self._landmark_to_pixel(lm[idx], w, h)
            for idx in MOUTH_INDICES
        }
        mar = _compute_mar(mouth_dict)

        # Các điểm đường bao môi đã sắp thứ tự để phục vụ việc vẽ
        # Dùng nhiều điểm hơn nhóm tính MAR để đường viền trực quan hơn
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
        """Giải phóng tài nguyên MediaPipe."""
        self._face_landmarker.close()
