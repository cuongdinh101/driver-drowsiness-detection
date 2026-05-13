ALERT SOUND — SETUP INSTRUCTIONS
=================================

Place your alert sound file in this directory with the filename:

    alert.wav

Requirements for the sound file
---------------------------------
- Format  : WAV  (recommended: 16-bit PCM, 44100 Hz, mono or stereo)
- Duration : 1–3 seconds is ideal; the system loops the file while
             the DROWSY state is active and stops it automatically
             when the driver's eyes open again.

Where to get a free alert sound
---------------------------------
1. freesound.org  — search for "alarm", "beep", or "alert"
   (filter by Creative Commons / public domain licence)

2. zapsplat.com   — free registration, large library of alert tones

3. Generate one yourself with Audacity (free, open-source):
   - Generate > Tone  (Sine wave, 880 Hz, 1 second)
   - Export as WAV

4. Any short alarm / beep WAV from your own resources.

What happens if alert.wav is missing
--------------------------------------
The system detects the missing file at startup and continues running
without sound. All visual alerts (on-screen text, coloured indicators)
remain fully functional. A message is printed to the console:

    [INFO] Sound file not found — running in silent mode.

(No crash, no error dialog — purely graceful degradation.)
