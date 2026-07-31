# Driver Drowsiness Detection System

> Real-time driver fatigue monitoring using Computer Vision, MediaPipe FaceMesh, and OpenCV.

---

## Demo

![DROWSY detection demo](screenshots/demo_20260727_050044_237517.png)

Live webcam detection at 29 FPS. The observed EAR (`0.156`) is below the
configured threshold (`0.224`), so the system displays the DROWSY warning,
highlights both eye contours, increments the alert counter, and plays the
audible alarm.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Features](#2-features)
3. [Tech Stack](#3-tech-stack)
4. [System Architecture](#4-system-architecture)
5. [Folder Structure](#5-folder-structure)
6. [Installation](#6-installation)
7. [How to Run](#7-how-to-run)
8. [Keyboard Controls](#8-keyboard-controls)
9. [Testing Scenarios](#9-testing-scenarios)
10. [Logs and Session Reports](#10-logs-and-session-reports)
11. [Limitations](#11-limitations)
12. [Future Improvements](#12-future-improvements)
13. [Future Database / Cloud Architecture](#13-future-database--cloud-architecture)

---

## 1. Project Overview

**Driver Drowsiness Detection System** is a real-time computer vision application that monitors a driver's face through a webcam and detects signs of drowsiness — prolonged eye closure and yawning.

When drowsiness is detected, the system triggers an audible alert, updates a live dashboard on-screen, and logs every event to a CSV file. At the end of each session, a summary report is generated with a risk level assessment and safety recommendation.

| | |
|---|---|
| **Course** | Computer Vision (Thị giác máy tính) |
| **Platform** | Tested on macOS; expected to work on Linux / Windows with compatible webcam and dependencies |
| **Language** | Python 3.9+ |
| **Camera** | Standard webcam (USB or built-in) |
| **Internet required** | No — fully local processing |

### Why local processing?

- **Low latency** — alert fires within milliseconds, no network round-trip
- **Privacy** — raw video never leaves the device
- **Reliability** — works without Wi-Fi or mobile data

---

## 2. Features

| Feature | Description |
|---------|-------------|
| **Real-time face tracking** | MediaPipe FaceMesh detects 468 landmarks at 25–30 FPS |
| **EAR-based eye monitoring** | Uses the lower EAR of both eyes, so sustained one-eye or two-eye closure triggers WARNING after 0.35s and DROWSY after 0.70s |
| **MAR-based yawn detection** | 3-pair vertical landmark model; confirms mouth opening above 0.30 for 0.50s and plays an audible alert |
| **Auto EAR calibration** | 5-second startup phase computes a personalised threshold per user |
| **Recalibration on demand** | Press C at any time to recalibrate without restarting |
| **Fatigue Score (0–100%)** | Accumulates across DROWSY / WARNING states and yawn events; decays at rest |
| **Audible alert** | Non-blocking pygame sound with 3-second cooldown; graceful fallback if file missing |
| **Live dashboard** | Semi-transparent overlay: STATE / EAR / THR / MAR / ALERTS / YAWNS / FATIGUE / FPS |
| **CSV session logging** | Every DROWSY alert and yawn is logged with timestamp and fatigue level |
| **Session summary report** | On quit: duration, alert count, yawn count, max/avg fatigue, risk level, recommendation |
| **Keyboard controls** | Q quit · R full reset · C recalibrate — all debounced to prevent key-repeat spam |

---

## 3. Tech Stack

| Layer | Library | Version | Purpose |
|-------|---------|---------|---------|
| Face detection | `mediapipe` | **0.10.9** (pinned) | FaceMesh — 468 3D landmarks |
| Image processing | `opencv-contrib-python` | 4.13.0 | Webcam capture, drawing, display |
| Numerics | `numpy` | 2.0.2 | Euclidean distance for EAR / MAR |
| Audio | `pygame` | 2.6.1 | Non-blocking alert sound |
| Language | Python | 3.9+ | Core runtime |

> **Why mediapipe 0.10.9?**
> Versions 0.10.10 and later removed the `mp.solutions` API on macOS. This project depends on `mp.solutions.face_mesh` and must pin to 0.10.9.

> **Why MediaPipe instead of dlib?**
> dlib requires compiling C++ extensions and a 68 MB shape predictor model. MediaPipe ships as a pure-Python wheel, runs faster on Apple Silicon, and provides 468 landmarks (vs. dlib's 68).

---

## 4. System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         main.py                             │
│                                                             │
│  ┌──────────┐   ┌──────────────┐   ┌─────────────────────┐  │
│  │  Webcam  │──▶│   Detector   │──▶│    AlertSystem      │  │
│  │ (OpenCV) │   │ (MediaPipe)  │   │  state machine      │  │
│  └──────────┘   └──────────────┘   │  fatigue score      │  │
│                       │            │  pygame sound       │  │
│                       │            └──────────┬──────────┘  │
│                       ▼                       ▼             │
│               ┌──────────────┐    ┌─────────────────────┐   │
│               │   Drawing    │    │  DrowsinessLogger   │   │
│               │  (OpenCV)    │    │  CSV per session    │   │
│               └──────┬───────┘    └─────────────────────┘   │
│                      ▼                                      │
│               ┌──────────────┐    ┌─────────────────────┐   │
│               │ cv2.imshow() │    │   SessionReport     │   │
│               └──────────────┘    │  risk assessment    │   │
│                                   │  reports/*.txt      │   │
│                                   └─────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

### Per-frame data flow

```
Webcam Frame (BGR)
      │
      ▼
cv2.flip()  ──── mirror effect
      │
      ▼
Detector.process_frame()
  ├── BGR → RGB
  ├── MediaPipe FaceMesh inference
  ├── 6 landmarks × 2 eyes → EAR = (‖p2-p6‖ + ‖p3-p5‖) / (2 × ‖p1-p4‖)
  └── 8 mouth landmarks  → MAR = mean(v1, v2, v3) / horizontal
      │
      ▼
AlertSystem.update(ear, mar, face_detected)
  ├── track continuous eye-closure / mouth-opening durations
  ├── state: NORMAL / WARNING / DROWSY
  ├── fatigue_score: +15.0 / +4.5 / −3.0 per second; +8.0 on yawn
  └── pygame sound if DROWSY (3s cooldown)
      │
      ▼
DrowsinessLogger.log_event()   ← edge-triggered, de-bounced 60 frames
      │
      ▼
Drawing → cv2.imshow() → cv2.waitKey(1) → keyboard Q / R / C
      │
      ▼  (on Q)
generate_report()   → prints summary + saves reports/session_summary_*.txt
```

### Module responsibilities

| Module | Role |
|--------|------|
| `detector.py` | MediaPipe FaceMesh wrapper; computes EAR and MAR from landmark pixel coordinates |
| `alert.py` | Time-based state machine, fatigue score, sound cooldown |
| `logger.py` | Writes timestamped CSV events; de-bounced to avoid duplicates |
| `session_report.py` | Generates end-of-session summary; calculates risk level; saves report file |
| `config.py` | Single source of truth for all thresholds, colours, paths, and timing constants |
| `main.py` | OpenCV capture loop; calibration phase; all drawing helpers; keyboard handling |

---

## 5. Folder Structure

```
Driver_drowsiness_detection/
├── main.py              Entry point — webcam loop, drawing, keyboard
├── detector.py          MediaPipe FaceMesh wrapper; EAR / MAR calculation
├── alert.py             AlertSystem — state machine, sound, fatigue score
├── logger.py            CSV event logger
├── session_report.py    End-of-session risk report generator
├── config.py            All constants, thresholds, colours
├── requirements.txt     Pinned dependencies (mediapipe==0.10.9)
├── CLAUDE.md            AI assistant context / handoff documentation
├── README.md            This file
│
├── sounds/
│   └── alert.wav        Short double-beep alert (generated via Python wave)
│
├── screenshots/         Created when S is pressed — annotated demo frames
│   └── demo_YYYYMMDD_HHMMSS_microseconds.png
│
├── logs/                Created automatically — one CSV per session
│   └── drowsiness_log_YYYYMMDD_HHMMSS.csv
│
└── reports/             Created automatically — one summary per session
    └── session_summary_YYYYMMDD_HHMMSS.txt
```

---

## 6. Installation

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

> Do **not** upgrade mediapipe beyond 0.10.9. Newer versions removed the `mp.solutions` API
> on macOS and will cause an `AttributeError` at startup.

### Verify installation

```bash
python3 -c "import mediapipe as mp; print(mp.solutions.face_mesh)"
# Expected: <class 'mediapipe.python.solutions.face_mesh.FaceMesh'>

python3 -c "import cv2; print(cv2.__version__)"
# Expected: 4.x.x
```

---

## 7. How to Run

```bash
python3 main.py
```

### Command-line options

```bash
# Select a different camera
python3 main.py --camera 1

# Start immediately with the default EAR threshold (0.25)
python3 main.py --skip-calibration

# Use a manual threshold; calibration is skipped automatically
python3 main.py --ear-threshold 0.24

# Opt in to saving an annotated frame when each DROWSY event starts
python3 main.py --auto-screenshot

# Combine camera selection with a manual threshold
python3 main.py --camera 1 --ear-threshold 0.24 --auto-screenshot

# Show all options
python3 main.py --help
```

Camera IDs must be zero or greater. Manual EAR thresholds must be between 0 and 1.
Automatic screenshots are disabled by default because frames may contain
personally identifiable visual data.

### Startup sequence

```
[INFO] Starting calibration — please look at the camera with eyes open.
[INFO] Log file: logs/drowsiness_log_20260512_143022.csv

  [ Calibration screen — 5 seconds ]

[INFO] Calibration OK: baseline_ear=0.3214  threshold=0.2411  samples=142
```

**During the 5-second calibration:**
- Look directly at the camera with your eyes fully open
- Stay still — the system is measuring your personal EAR baseline
- Brief blinks and tracking spikes are filtered using percentile trimming and the median
- If fewer than 30 valid samples are collected, the system falls back to the default threshold (0.25)

**After calibration:**
The main detection loop starts. The status panel in the top-left shows live values.

---

## 8. Keyboard Controls

| Key | Action | Notes |
|-----|--------|-------|
| `Q` | Quit session | Saves SESSION_END to CSV; prints + saves session summary report |
| `R` | Full reset | ALERTS → 0, YAWNS → 0, FATIGUE → 0%; EAR threshold is kept |
| `C` | Recalibrate EAR | Runs 5-second calibration again; ALERTS / YAWNS / FATIGUE are kept |
| `S` | Save screenshot | Writes the current annotated frame to `screenshots/` |

Action keys have a **0.5-second debounce** — holding a key down will not cause repeated actions.

---

## 9. Testing Scenarios

| # | Scenario | How to trigger | Expected result |
|---|----------|----------------|-----------------|
| 1 | Normal state | Eyes open, look at camera | STATE: NORMAL (green), FATIGUE slowly decreasing |
| 2 | Warning | Partially close eyes for ~0.4 s | STATE: WARNING (orange) |
| 3 | Drowsy alert | Close eyes fully for ~0.8 s | STATE: DROWSY (red), beep plays, ALERTS +1 |
| 4 | Yawn detection | Open mouth wide for ~0.5 s | YAWNS +1, FATIGUE +8, "YAWNING DETECTED" label |
| 5 | Fatigue accumulation | Alternate eye closing | FATIGUE% climbs toward red zone |
| 6 | R key reset | Press R once | ALERTS=0, YAWNS=0, FATIGUE=0%; THR unchanged |
| 7 | C recalibrate | Press C | Calibration screen appears; ALERTS/YAWNS kept |
| 8 | Key debounce | Hold R for 3 seconds | Terminal prints exactly one reset message |
| 9 | No face detected | Cover camera | Counters decay slowly; no false alert |
| 10 | Quit and report | Press Q | Terminal prints session summary; report saved to reports/ |

### Verified webcam smoke test

A functional webcam test was completed on macOS on **2026-07-27**. This was a
short end-to-end smoke test, not a statistical accuracy study.

| Measurement | Result |
|-------------|--------|
| Calibration samples | 136 |
| Open-eye EAR baseline | 0.2990 |
| Personal EAR threshold | 0.2242 |
| Triggered DROWSY events | 2 |
| Triggered yawn events | 1 |
| DROWSY EAR observations | 0.0946 and 0.0801 |
| Yawn MAR observation | 0.9506 |
| Max / average fatigue | 12% / 2.4% |
| Session result | Completed without a crash; CSV log and summary report created |

The observed DROWSY EAR values were below the calibrated threshold, while the
yawn MAR value was above `MAR_THRESHOLD=0.30`, matching the expected decision
logic.

### Automated tests

Install the development dependencies and run the test suite:

```bash
pip install -r requirements-dev.txt
pytest -q
```

Current result:

```text
40 passed
```

---

## 10. Logs and Session Reports

### CSV Event Log

Each session creates: `logs/drowsiness_log_YYYYMMDD_HHMMSS.csv`

| Column | Example | Description |
|--------|---------|-------------|
| `timestamp` | `2026-05-12 14:30:22.451` | Wall-clock time of the event |
| `event_type` | `DROWSY_ALERT` | SESSION_START / SESSION_END / DROWSY_ALERT / YAWN_DETECTED |
| `ear_value` | `0.182` | EAR at the moment of the event |
| `mar_value` | `0.341` | MAR at the moment of the event |
| `state` | `DROWSY` | System state at the moment of the event |
| `details` | `Alert #3  fatigue=67%` | Human-readable context including fatigue level |

### Session Summary Report

On quit (Q), a summary is printed to the terminal and saved to `reports/session_summary_YYYYMMDD_HHMMSS.txt`:

```
======================================================
  DRIVER DROWSINESS DETECTION — SESSION SUMMARY
======================================================
  Date / Time     : 2026-05-13 13:19:12
  Session Duration: 8m 09s
------------------------------------------------------
  DROWSY Alerts   : 3
  Yawns Detected  : 2
  Max Fatigue     : 74%
  Avg Fatigue     : 31.4%
------------------------------------------------------
  Risk Level      : [ HIGH ]
  Recommendation  : Stop driving. Take rest immediately.
------------------------------------------------------
  Log File        : logs/drowsiness_log_20260513_131803.csv
======================================================
```

**Risk level logic:**

| Risk | Condition |
|------|-----------|
| `HIGH` | DROWSY alerts ≥ 5, OR max fatigue ≥ 70% |
| `MEDIUM` | DROWSY alerts ≥ 2, OR max fatigue ≥ 40% |
| `LOW` | Below both thresholds |

### Live On-Screen Dashboard

```
┌──────────────────────────────┐
│ STATE  : DROWSY              │  ← red / orange / green
│ EAR    : 0.181               │  ← red when below threshold
│ THR    : 0.241 [CAL]         │  ← [CAL] = calibrated, [DEF] = default
│ MAR    : 0.289               │
│ ALERTS : 3                   │
│ YAWNS  : 2                   │
│ FATIGUE: 74%                 │  ← green < 30%, orange < 60%, red ≥ 61%
│──────────────────────────────│
│ YAWNING DETECTED             │  ← shown only when yawn is active
└──────────────────────────────┘
```

---

## 11. Limitations

| Limitation | Detail |
|------------|--------|
| **Lighting dependent** | Poor lighting reduces FaceMesh accuracy. Works best in a well-lit environment facing the driver. |
| **Single face only** | `MAX_NUM_FACES = 1` — monitors one person at a time. |
| **No head pose** | Does not detect nodding or sustained sideways gaze. A driver could be drowsy while keeping eyes open. |
| **Fixed camera angle** | Accuracy degrades at steep side angles to the face. |
| **Glasses interference** | Reflective or thick-framed glasses may affect EAR accuracy. |
| **Heuristic thresholds** | EAR calibration factor (0.75) and time thresholds are heuristic — no clinical validation. |
| **No long-term database persistence** | Events are saved to CSV / session reports, but there is no database for multi-session driver history yet. |
| **macOS SDL2 warning** | `Class SDLApplication implemented in both cv2 and pygame` appears in stderr — harmless. |

---

## 12. Future Improvements

### Near-term

- [ ] **Head pose estimation** — Use MediaPipe 3D landmarks to detect nodding or sideways gaze
- [ ] **Improve session summary report** — Add charts, PDF or HTML export to the existing session summary
- [x] **Opt-in auto-screenshot on DROWSY** — Enable with `--auto-screenshot`
- [x] **Configurable startup via CLI** — `--camera`, `--skip-calibration`, `--ear-threshold`

### Medium-term

- [ ] **EAR / MAR trend chart** — Draw a rolling sparkline on the OpenCV frame using `collections.deque`
- [ ] **User profile** — Store calibrated EAR threshold per user in a JSON file; load on startup by name
- [ ] **Multi-session fatigue tracking** — Flag drivers who had repeated DROWSY events across sessions

### Long-term

- [ ] **Streamlit web dashboard** — Live video stream + EAR/MAR charts + session history
- [ ] **CNN / LSTM classifier** — Train on EAR time-series for more robust, model-based drowsiness detection
- [ ] **Multi-face support** — Monitor all occupants (useful for fleet buses or shared vehicles)

---

## 13. Future Database / Cloud Architecture

The current system is a **standalone edge application**. Below is the full roadmap from the current state to a production fleet-safety platform.

### Database Roadmap

| Stage | Technology | What it adds |
|-------|-----------|--------------|
| **Stage 1 (current)** | CSV + TXT files | Event log per session, summary report per session |
| **Stage 2** | SQLite | Persistent local DB; query sessions by date / driver / risk level |
| **Stage 3** | MySQL / PostgreSQL | Multi-user support; shared DB for a small fleet |
| **Stage 4** | FastAPI backend | REST API layer; decouple frontend from DB |
| **Stage 5** | Dashboard (Streamlit / Grafana) | Visual history, trends, per-driver risk profile |
| **Stage 6** | AWS RDS + S3 | Managed cloud DB; store event logs and report files in S3 |

**Why a database is needed:**
- Store data for many drivers across many sessions
- Query fatigue trends over time per driver
- Flag drivers with repeated HIGH-risk sessions
- Support health monitoring (not diagnosis — only pattern detection)

### Cloud Architecture (Fleet-Scale)

```
┌───────────────────────────────────────────────────────────────────┐
│  EDGE LAYER  (vehicle / laptop with webcam)                       │
│                                                                   │
│   Driver Drowsiness Detection (this project)                      │
│   + lightweight event publisher (MQTT / HTTP POST)                │
│                                                                   │
│   Sends: DROWSY_ALERT, YAWN_DETECTED, fatigue score, EAR value    │
│   Does NOT send: raw video stream  ← privacy by design            │
└────────────────────────────┬──────────────────────────────────────┘
                             │  4G / 5G / Wi-Fi
                             ▼
┌───────────────────────────────────────────────────────────────────┐
│  INGESTION LAYER  (AWS)                                           │
│                                                                   │
│   API Gateway (REST / MQTT)  →  SQS Queue (async buffer)         │
│                                                                   │
│   Handles bursts; events are not lost if processing is slow       │
└────────────────────────────┬──────────────────────────────────────┘
                             │
                             ▼
┌───────────────────────────────────────────────────────────────────┐
│  PROCESSING LAYER  (AWS Lambda)                                   │
│                                                                   │
│   ┌─────────────────────┐    ┌─────────────────────────────────┐  │
│   │  Event Processor    │    │  Alert Service                  │  │
│   │  - validate input   │───▶│  - push notification to driver  │  │
│   │  - compute risk     │    │  - email / SMS to fleet manager │  │
│   │  - write to DB      │    └─────────────────────────────────┘  │
│   └─────────────────────┘                                         │
└────────────────────────────┬──────────────────────────────────────┘
                             │
                             ▼
┌───────────────────────────────────────────────────────────────────┐
│  STORAGE LAYER  (AWS)                                             │
│                                                                   │
│   RDS (MySQL)        — structured session + event data            │
│   S3                 — CSV logs, report TXT files, snapshots      │
│   CloudWatch Logs    — system monitoring, error tracking          │
└────────────────────────────┬──────────────────────────────────────┘
                             │
                             ▼
┌───────────────────────────────────────────────────────────────────┐
│  DASHBOARD LAYER                                                  │
│                                                                   │
│   Fleet Manager Dashboard (Grafana / Metabase)                    │
│   - live alert feed per vehicle                                   │
│   - per-driver fatigue history and risk score                     │
│   - daily / weekly session reports                                │
│                                                                   │
│   Driver Mobile App (React Native)                                │
│   - personal fatigue history                                      │
│   - rest recommendations                                          │
└───────────────────────────────────────────────────────────────────┘
```

### Key Design Decisions

| Concern | Decision | Reason |
|---------|----------|--------|
| **Privacy** | Process video on-device; send only derived metrics | Raw video never leaves the vehicle |
| **Latency** | Alert fires on-device; cloud is for logging / analytics only | Driver warning must not depend on network |
| **Offline resilience** | Local event buffer; sync when connectivity is restored | Works in tunnels, rural areas, offline |
| **Scalability** | Stateless Lambda per event | Scales to thousands of vehicles with no re-architecture |
| **Cost efficiency** | S3 for files, RDS only for structured queries | Minimise DB storage cost for large fleets |

---

## License

This project was developed as a university assignment for the Computer Vision course.

---

*Built with OpenCV · MediaPipe FaceMesh · Python 3.9+*
