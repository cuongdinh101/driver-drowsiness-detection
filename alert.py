# alert.py — Alert system: state machine, sound, counter tracking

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

# ── Optional pygame import ────────────────────────────────────────────────────
try:
    import pygame
    pygame.mixer.init()
    _PYGAME_AVAILABLE = True
except (ImportError, Exception):
    _PYGAME_AVAILABLE = False


def _load_sound(path: str):
    """
    Attempt to load an alert sound.  Returns a pygame.mixer.Sound object
    on success, or None if pygame is unavailable or the file is missing.
    """
    if not _PYGAME_AVAILABLE:
        return None
    if not os.path.isfile(path):
        return None
    try:
        return pygame.mixer.Sound(path)
    except Exception:
        return None


class AlertSystem:
    """
    Stateful alert system that tracks consecutive frame counters and
    produces a state string: "NORMAL", "WARNING", or "DROWSY".

    Public attributes
    -----------------
    state           : str   — current state ("NORMAL" | "WARNING" | "DROWSY")
    yawn_detected   : bool  — True while a yawn is actively detected
    alert_count     : int   — cumulative number of DROWSY events this session
    yawn_count      : int   — cumulative number of yawn events this session
    eye_counter     : int   — consecutive frames where EAR < threshold
    mar_counter     : int   — consecutive frames where MAR > threshold
    """

    # ── State constants ───────────────────────────────────────────────────────
    STATE_NORMAL  = "NORMAL"
    STATE_WARNING = "WARNING"
    STATE_DROWSY  = "DROWSY"

    def __init__(self, ear_threshold: float = EAR_THRESHOLD):
        self._ear_threshold = ear_threshold   # can be updated after calibration

        self._sound = _load_sound(ALERT_SOUND_PATH)
        self._sound_playing = False
        self._last_sound_time = 0.0

        # Counters
        self.eye_counter   = 0
        self.mar_counter   = 0
        self.alert_count   = 0
        self.yawn_count    = 0
        self.fatigue_score = 0.0

        # Derived flags / state
        self.state          = self.STATE_NORMAL
        self.yawn_detected  = False

        # Track previous state so we can count edge-triggered events
        self._prev_state    = self.STATE_NORMAL
        self._prev_yawn     = False

        # Time-based detection state
        self._eye_closed_since = None
        self._mouth_open_since = None
        self._last_update_time = None

    # ── Public API ────────────────────────────────────────────────────────────

    def update(
        self,
        ear: float,
        mar: float,
        face_detected: bool,
        now: float = None,
    ) -> str:
        """
        Call once per frame with the current EAR, MAR, and face-detected flag.
        ``now`` accepts a monotonic timestamp for deterministic tests. Runtime
        callers can omit it.

        Returns
        -------
        str  — one of "NORMAL", "WARNING", "DROWSY"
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
            # Tracking continuity was lost. Start timing observations again
            # instead of counting the unobserved interval as eye closure/yawn.
            self.eye_counter = 0
            self.mar_counter = 0
            self._eye_closed_since = None
            self._mouth_open_since = None
            self._prev_state = self.STATE_NORMAL
            self._prev_yawn = False
            elapsed = 0.0

        if not face_detected:
            # No face → return to a clean NORMAL state while counters and
            # fatigue decay. Reset edge flags so future events are counted.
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

        # ── EAR counter ───────────────────────────────────────────────────────
        if ear < self._ear_threshold:
            self.eye_counter += 1
            if self._eye_closed_since is None:
                self._eye_closed_since = now
        else:
            self.eye_counter = 0
            self._eye_closed_since = None

        # ── MAR counter ───────────────────────────────────────────────────────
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

        # ── Determine yawn (leading-edge counter) ─────────────────────────────
        if mouth_open_duration >= MAR_YAWN_SECONDS:
            self.yawn_detected = True
        else:
            self.yawn_detected = False

        # Count and alert only on the leading edge (first threshold crossing).
        yawn_started = self.yawn_detected and not self._prev_yawn
        if yawn_started:
            self.yawn_count += 1

        # ── Determine drowsiness state ────────────────────────────────────────
        if eye_closed_duration >= EAR_DROWSY_SECONDS:
            new_state = self.STATE_DROWSY
        elif eye_closed_duration >= EAR_WARNING_SECONDS:
            new_state = self.STATE_WARNING
        else:
            new_state = self.STATE_NORMAL

        # Count alert on leading edge (NORMAL/WARNING → DROWSY)
        if new_state == self.STATE_DROWSY and self._prev_state != self.STATE_DROWSY:
            self.alert_count += 1

        # ── Update fatigue score ──────────────────────────────────────────────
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

        # Persist state for next frame
        self._prev_state = new_state
        self._prev_yawn  = self.yawn_detected
        self.state       = new_state

        return self.state

    def reset(self):
        """Reset all counters and state (keep cumulative counts intact)."""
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
        """Full reset including cumulative alert / yawn counts."""
        self.reset()
        self.alert_count   = 0
        self.yawn_count    = 0
        self.fatigue_score = 0.0

    @property
    def ear_threshold(self) -> float:
        return self._ear_threshold

    def set_threshold(self, threshold: float) -> None:
        """Update EAR threshold (call after calibration)."""
        self._ear_threshold = threshold

    # ── Private helpers ───────────────────────────────────────────────────────

    def _decay_counters(self):
        """Gradually decay counters when no face is detected."""
        self.eye_counter = max(0, self.eye_counter - 1)
        self.mar_counter = max(0, self.mar_counter - 1)

    _SOUND_COOLDOWN = 3.0   # seconds between repeat plays while DROWSY

    def _update_sound(self, state: str, yawn_started: bool = False):
        """Play once for a new yawn, or repeat with cooldown while DROWSY."""
        if not _PYGAME_AVAILABLE or self._sound is None:
            return

        if yawn_started:
            try:
                self._sound.stop()
                self._sound.play()
                self._last_sound_time = time.time()
                # Let this one-shot finish; the following NORMAL frame should
                # not cut the yawn notification off.
                self._sound_playing = False
            except Exception:
                pass
            return

        if state == self.STATE_DROWSY:
            now = time.time()
            if now - self._last_sound_time >= self._SOUND_COOLDOWN:
                try:
                    self._sound.stop()   # cut off any still-running play
                    self._sound.play()   # play once (no loop)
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
