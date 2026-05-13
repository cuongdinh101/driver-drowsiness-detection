# Driver Drowsiness Detection System

> Real-time driver fatigue monitoring using Computer Vision, MediaPipe FaceMesh, and OpenCV.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Problem Statement](#2-problem-statement)
3. [Key Features](#3-key-features)
4. [Technology Stack](#4-technology-stack)
5. [System Architecture](#5-system-architecture)
6. [Data Flow](#6-data-flow)
7. [Folder Structure](#7-folder-structure)
8. [How to Install](#8-how-to-install)
9. [How to Run](#9-how-to-run)
10. [Keyboard Controls](#10-keyboard-controls)
11. [Testing Scenarios](#11-testing-scenarios)
12. [Logs and Output](#12-logs-and-output)
13. [Limitations](#13-limitations)
14. [Future Improvements](#14-future-improvements)
15. [Future Cloud Architecture](#15-future-cloud-architecture)

---

## 1. Project Overview

**Driver Drowsiness Detection System** is a real-time computer vision application that monitors a driver's facial features through a webcam and detects signs of drowsiness — specifically prolonged eye closure and yawning.

When drowsiness is detected, the system triggers an audible alert, updates a live on-screen dashboard, and logs every event to a CSV file for post-session analysis.

| | |
|---|---|
| **Course** | Computer Vision (Thị giác máy tính) |
| **Platform** | macOS / Linux / Windows |
| **Language** | Python 3.9+ |
| **Camera** | Standard webcam (USB or built-in) |

---

## 2. Problem Statement

Driver fatigue is one of the leading causes of road accidents worldwide. Studies show that drowsy driving impairs reaction time and judgement similarly to alcohol intoxication. Yet most vehicles today have no real-time fatigue monitoring system.

This project addresses the problem with a **lightweight, camera-only solution** that requires no specialised hardware — only a laptop or dashcam with a forward-facing camera.

**Goals:**
- Detect eye closure using the Eye Aspect Ratio (EAR) algorithm
- Detect yawning using the Mouth Aspect Ratio (MAR) algorithm
- Warn the driver immediately with sound and a visual alert
- Track cumulative fatigue over a session with a Fatigue Score
- Log all events for safety review

---

## 3. Key Features

| Feature | Description |
|---------|-------------|
| **Real-time face tracking** | MediaPipe FaceMesh detects 468 landmarks at 25–30 FPS |
| **EAR-based eye monitoring** | Soukupová & Čech formula; triggers WARNING at 10 frames, DROWSY at 20 frames |
| **MAR-based yawn detection** | 3-pair vertical landmark model for stability; confirms yawn at 15 frames |
| **Auto EAR Calibration** | 5-second startup phase computes a personalised threshold per user |
| **Fatigue Score (0–100)** | Accumulates across DROWSY/WARNING states and yawn events; decays at rest |
| **Audible alert** | Non-blocking pygame sound with 3-second cooldown; graceful fallback if file missing |
| **Live dashboard** | Semi-transparent overlay: STATE / EAR / THR / MAR / ALERTS / YAWNS / FATIGUE / FPS |
| **CSV session logging** | Every DROWSY alert and yawn event is logged with timestamp and fatigue level |
| **Keyboard controls** | Q quit · R full reset · C recalibrate — all debounced to prevent key-repeat spam |

---

## 4. Technology Stack

| Layer | Library | Version | Purpose |
|-------|---------|---------|---------|
| Face detection | `mediapipe` | **0.10.9** (pinned) | FaceMesh — 468 3D landmarks |
| Image processing | `opencv-python` | 4.13.0 | Webcam capture, drawing, display |
| Numerics | `numpy` | 2.0.2 | Euclidean distance (EAR/MAR) |
| Audio | `pygame` | 2.6.1 | Non-blocking alert sound |
| Language | Python | 3.9+ | Core runtime |

> **Why mediapipe 0.10.9?**
> Versions 0.10.10 and later removed the `mp.solutions` API on macOS. This project depends on `mp.solutions.face_mesh` and must pin to 0.10.9.

> **Why MediaPipe instead of dlib?**
> dlib requires compiling C++ extensions and downloading a 68MB shape predictor model. MediaPipe ships as a pure-Python wheel, runs faster on Apple Silicon, and provides 468 landmarks (vs. dlib's 68).

---

## 5. System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        main.py                              │
│  ┌──────────┐   ┌─────────────┐   ┌──────────────────────┐  │
│  │  Webcam  │──▶│  Detector   │──▶│    AlertSystem       │  │
│  │ (OpenCV) │   │ (MediaPipe) │   │  state machine       │  │
│  └──────────┘   └─────────────┘   │  fatigue score       │  │
│                      │            │  pygame sound        │  │
│                      │            └──────────┬───────────┘  │
│                      │                       │              │
│                      ▼                       ▼              │
│               ┌─────────────┐       ┌────────────────┐      │
│               │  Drawing    │       │ DrowsinessLogger│      │
│               │  (OpenCV)   │       │  CSV per session│      │
│               └──────┬──────┘       └────────────────┘      │
│                      │                                      │
│                      ▼                                      │
│               ┌─────────────┐                              │
│               │  cv2.imshow │                              │
│               └─────────────┘                              │
└─────────────────────────────────────────────────────────────┘
```

### Module Responsibilities

| Module | Role |
|--------|------|
| `detector.py` | Wraps MediaPipe FaceMesh; computes EAR and MAR from landmark pixel coordinates |
| `alert.py` | Stateful alert system: frame counters, state machine, fatigue score, sound cooldown |
| `logger.py` | Writes timestamped CSV events; de-bounced to avoid duplicate entries |
| `config.py` | Single source of truth for all thresholds, colours, paths, and timing constants |
| `main.py` | OpenCV capture loop; calibration phase; all drawing helpers; keyboard handling |

---

## 6. Data Flow

```
Webcam Frame (BGR)
        │
        ▼
  cv2.flip()  ──── mirror effect
        │
        ▼
  Detector.process_frame()
    ├── convert BGR → RGB
    ├── MediaPipe FaceMesh inference
    ├── extract 6 landmarks × 2 eyes → compute EAR
    │       EAR = (‖p2-p6‖ + ‖p3-p5‖) / (2 × ‖p1-p4‖)
    └── extract 8 mouth landmarks → compute MAR
            MAR = mean(v1, v2, v3) / horizontal
        │
        ▼
  AlertSystem.update(ear, mar, face_detected)
    ├── increment / reset eye_counter
    ├── increment / reset mar_counter
    ├── determine yawn_detected (leading edge)
    ├── determine state: NORMAL / WARNING / DROWSY
    ├── update fatigue_score (+0.50 / +0.15 / -0.10 per frame)
    ├── add yawn bonus +8.0 on yawn leading edge
    └── trigger pygame sound if DROWSY (3s cooldown)
        │
        ▼
  DrowsinessLogger.log_event()   ← edge-triggered, de-bounced 60 frames
        │
        ▼
  Drawing on frame
    ├── eye contours (red = closed / green = open)
    ├── mouth contour (yellow = yawning)
    ├── status panel (STATE / EAR / THR / MAR / ALERTS / YAWNS / FATIGUE)
    ├── central alert text (DROWSY! blink / WARNING)
    ├── FPS counter
    └── bottom bar (keyboard hints)
        │
        ▼
  cv2.imshow()  →  cv2.waitKey(1)  →  keyboard handling
```

---

## 7. Folder Structure

```
Driver_drowsiness_detection/
├── main.py              Entry point — webcam loop, drawing, keyboard
├── detector.py          MediaPipe FaceMesh wrapper, EAR/MAR calculation
├── alert.py             AlertSystem — state machine, sound, fatigue score
├── logger.py            CSV event logger
├── config.py            All constants, thresholds, colours
├── requirements.txt     Pinned dependencies
├── CLAUDE.md            Project documentation for AI assistant context
├── README.md            This file
│
├── sounds/
│   └── alert.wav        Short double-beep alert sound (generated via Python wave)
│
└── logs/                Created automatically on first run
    └── drowsiness_log_YYYYMMDD_HHMMSS.csv
```

---

## 8. How to Install

### Prerequisites

- Python 3.9 or higher
- A working webcam
- macOS / Linux / Windows

### Steps

```bash
# 1. Clone or download the project
cd Driver_drowsiness_detection

# 2. Create and activate a virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate        # macOS / Linux
# venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt
```

**requirements.txt:**
```
opencv-python>=4.8.0
mediapipe==0.10.9
numpy>=1.24.0
pygame>=2.5.0
```

> Do **not** upgrade mediapipe beyond 0.10.9 — newer versions removed the `mp.solutions` API on macOS and will cause an `AttributeError` at startup.

### Verify Installation

```bash
python3 -c "import mediapipe as mp; print(mp.solutions.face_mesh)"
# Expected: <class 'mediapipe.python.solutions.face_mesh.FaceMesh'>

python3 -c "import cv2; print(cv2.__version__)"
# Expected: 4.x.x
```

---

## 9. How to Run

```bash
cd /Users/macbook/Driver_drowsiness_detection
python3 main.py
```

### Startup sequence

```
============================================================
  Driver Drowsiness Detection System
  Press Q to quit | Press R to reset | Press C to recalibrate
============================================================
  Starting calibration — please look at the camera with eyes open.
  Log file: logs/drowsiness_log_20260512_143022.csv

  [Calibration screen — 5 seconds]

  Calibration OK:  avg_open_ear=0.3214  threshold=0.2411  samples=142
```

**During the 5-second calibration screen:**
- Look directly at the camera with your eyes fully open
- Stay still — the system is measuring your personal open-eye EAR baseline
- A green `EAR: 0.xxx` value appears in the top-right when your face is detected
- If calibration collects fewer than 30 samples, it falls back to the default threshold (0.25)

**After calibration:**
The main detection loop starts. The status panel in the top-left corner shows live values.

---

## 10. Keyboard Controls

| Key | Action | Notes |
|-----|--------|-------|
| `Q` | Quit | Saves `SESSION_END` to CSV, releases webcam |
| `R` | Full reset | ALERTS → 0, YAWNS → 0, FATIGUE → 0%; EAR threshold kept |
| `C` | Recalibrate EAR | Runs 5-second calibration again; ALERTS/YAWNS/FATIGUE kept |

All keys have a **0.5-second debounce** — holding a key will not cause repeated actions.

---

## 11. Testing Scenarios

Run these scenarios after startup to verify the system is working correctly.

| # | Scenario | How to trigger | Expected result |
|---|----------|---------------|----------------|
| 1 | **Normal state** | Look at camera with eyes open | STATE: NORMAL (green), FATIGUE decreasing |
| 2 | **Warning** | Partially close eyes for ~0.4s | STATE: WARNING (orange) |
| 3 | **Drowsy alert** | Close eyes fully for ~0.8s | STATE: DROWSY (red), sound plays, ALERTS +1 |
| 4 | **Yawn detection** | Open mouth wide for ~0.5s | YAWNS +1, FATIGUE +8, "YAWNING DETECTED" label |
| 5 | **Fatigue accumulation** | Alternate closing eyes | FATIGUE% climbs toward red zone |
| 6 | **R key reset** | Press R once | ALERTS=0, YAWNS=0, FATIGUE=0%; THR unchanged |
| 7 | **C recalibrate** | Press C | Calibration screen appears; ALERTS/YAWNS kept |
| 8 | **Key debounce** | Hold R for 3 seconds | Terminal prints exactly one `[INFO] Counters reset.` |
| 9 | **No face** | Cover camera | "No face detected" warning, counters decay slowly |
| 10 | **Q quit** | Press Q | Terminal prints session summary; CSV saved |
| 11 | **CSV log** | Open `logs/*.csv` | Rows for SESSION_START, DROWSY_ALERT (fatigue=xx%), YAWN_DETECTED, SESSION_END |

---

## 12. Logs and Output

### CSV Log Format

Each session creates a file: `logs/drowsiness_log_YYYYMMDD_HHMMSS.csv`

| Column | Example | Description |
|--------|---------|-------------|
| `timestamp` | `2026-05-12 14:30:22.451` | Wall-clock time of the event |
| `event_type` | `DROWSY_ALERT` | One of: SESSION_START, SESSION_END, DROWSY_ALERT, YAWN_DETECTED |
| `ear_value` | `0.182` | EAR at the time of event |
| `mar_value` | `0.341` | MAR at the time of event |
| `state` | `DROWSY` | System state at the time of event |
| `details` | `Alert #3  fatigue=67%` | Human-readable context including fatigue level |

### Terminal Output

```
[INFO] Counters reset.
[INFO] Recalibrating…
[INFO] Recalibrated: avg_open_ear=0.3301  threshold=0.2476  samples=138

[INFO] Session summary:
       Total DROWSY alerts : 4
       Total yawns detected: 2
[INFO] Log saved to: logs/drowsiness_log_20260512_143022.csv
[INFO] Done.
```

### On-Screen Dashboard

```
┌──────────────────────────┐
│ STATE : DROWSY           │  ← red / orange / green
│ EAR   : 0.181            │  ← red when below threshold
│ THR   : 0.241 [CAL]      │  ← green = calibrated, white = default
│ MAR   : 0.289            │
│ ALERTS: 3                │
│ YAWNS : 2                │
│ FATIGUE: 74%             │  ← red when > 60%
│──────────────────────────│
│ YAWNING DETECTED         │  ← shown only when active
└──────────────────────────┘
```

---

## 13. Limitations

| Limitation | Detail |
|------------|--------|
| **Lighting dependent** | Poor lighting reduces FaceMesh accuracy. Works best in well-lit environments facing the driver. |
| **Single face only** | `MAX_NUM_FACES = 1` — monitors only one person. Suitable for single-driver use. |
| **No head pose estimation** | Does not detect nodding or looking sideways. A driver could be drowsy while keeping eyes open. |
| **Fixed camera angle** | Accuracy degrades if the camera is positioned at a steep side angle to the face. |
| **Glasses interference** | Reflective or thick-framed glasses may cause EAR readings to be slightly inaccurate. |
| **No ground truth validation** | Thresholds (EAR < threshold × 0.75, 20 frames) are heuristic; no clinical validation was performed. |
| **macOS SDL2 warnings** | `Class SDLApplication implemented in both cv2 and pygame` appears in stderr on macOS — harmless. |
| **No persistence across sessions** | Fatigue Score resets to 0 on each run; no long-term fatigue tracking. |

---

## 14. Future Improvements

### Near-term (low effort, high value)

- [ ] **Head pose estimation** — Use MediaPipe 3D landmarks to detect nodding or sustained sideways gaze. Increases detection accuracy for eyes-open drowsiness.
- [ ] **Session summary on quit** — Display a text overlay or terminal table showing total session time, average EAR, number of alerts.
- [ ] **Auto-screenshot on DROWSY** — Save a timestamped frame image to `snapshots/` whenever a DROWSY event is triggered. Useful for post-session review.

### Medium-term

- [ ] **SQLite logging** — Replace CSV with SQLite for easier querying, filtering by date/severity.
- [ ] **EAR/MAR trend chart** — Draw a rolling sparkline graph directly onto the OpenCV frame using a `collections.deque` buffer.
- [ ] **Multi-session fatigue tracking** — Persist fatigue history across sessions; flag drivers who had repeated DROWSY events in recent sessions.
- [ ] **Configurable thresholds via CLI** — Accept `--ear-threshold`, `--fps`, `--camera-id` as command-line arguments.

### Long-term

- [ ] **Streamlit web dashboard** — Stream the annotated video via WebSockets; show real-time EAR/MAR charts; display session history from SQLite.
- [ ] **Model-based drowsiness classification** — Train a small CNN or LSTM on EAR time-series sequences for more robust detection.
- [ ] **Multiple face support** — Monitor all occupants (useful for fleet buses or shared vehicles).

---

## 15. Future Cloud Architecture

The current system is a **standalone edge application**. For a production fleet-safety scenario, the architecture would extend as follows.

```
┌─────────────────────────────────────────────────────────────────────┐
│  EDGE LAYER (vehicle / dashcam device)                              │
│                                                                     │
│  ┌──────────────────────────────────────────────────┐               │
│  │  Driver Drowsiness Detection (this project)       │               │
│  │  + lightweight event publisher (MQTT / HTTP)      │               │
│  └──────────────────┬───────────────────────────────┘               │
│                     │  Events: DROWSY_ALERT, YAWN, fatigue score     │
└─────────────────────┼───────────────────────────────────────────────┘
                      │  (4G / 5G / WiFi)
                      ▼
┌─────────────────────────────────────────────────────────────────────┐
│  CLOUD INGESTION LAYER                                               │
│                                                                     │
│  ┌─────────────────┐    ┌──────────────────┐                        │
│  │  API Gateway    │───▶│  Message Queue   │  (AWS SQS / Kafka)     │
│  │  (REST / MQTT)  │    │  (async buffer)  │                        │
│  └─────────────────┘    └────────┬─────────┘                        │
└───────────────────────────────────┼────────────────────────────────┘
                                    │
┌───────────────────────────────────▼────────────────────────────────┐
│  PROCESSING LAYER                                                    │
│                                                                     │
│  ┌───────────────────┐   ┌──────────────────────────────────────┐   │
│  │  Stream Processor │   │  Alert Service                        │   │
│  │  (AWS Lambda /    │──▶│  - push notification to driver app    │   │
│  │   Flink)          │   │  - SMS / email to fleet manager       │   │
│  └───────────────────┘   └──────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────────────┐
│  STORAGE & ANALYTICS LAYER                                           │
│                                                                     │
│  ┌──────────────┐  ┌──────────────────┐  ┌────────────────────┐    │
│  │  Time-series │  │  Data Warehouse  │  │  ML Feature Store  │    │
│  │  DB          │  │  (Redshift /     │  │  (fatigue patterns │    │
│  │  (InfluxDB)  │  │   BigQuery)      │  │   per driver)      │    │
│  └──────────────┘  └──────────────────┘  └────────────────────┘    │
└─────────────────────────────────────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────────────┐
│  DASHBOARD LAYER                                                     │
│                                                                     │
│  ┌───────────────────────────┐   ┌───────────────────────────────┐  │
│  │  Fleet Manager Dashboard  │   │  Driver Mobile App            │  │
│  │  - live vehicle map       │   │  - personal fatigue history   │  │
│  │  - alert feed             │   │  - rest recommendations       │  │
│  │  - per-driver risk score  │   │  - gamified safety score      │  │
│  │  (Grafana / Metabase)     │   │  (React Native)               │  │
│  └───────────────────────────┘   └───────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
```

### Key Design Decisions for Cloud Extension

| Concern | Decision | Rationale |
|---------|----------|-----------|
| **Privacy** | Process video on-device; send only derived metrics (EAR, state, fatigue) | Raw video never leaves the vehicle |
| **Connectivity** | Async queue with local buffer | Works offline; events sync when connectivity restored |
| **Latency** | Alert stays on-device; cloud is for logging/analytics only | Driver warning must not depend on network |
| **Scalability** | Stateless Lambda per event | Scales to thousands of vehicles without re-architecture |
| **ML improvement** | Federated learning from anonymised EAR sequences | Improves detection model without centralising raw data |

---

## License

This project was developed as a university assignment for the Computer Vision course.

---

*Built with OpenCV + MediaPipe FaceMesh · Python 3.9+*
