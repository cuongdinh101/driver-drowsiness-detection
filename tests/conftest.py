import os


# Keep pygame and matplotlib headless during automated tests.
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("MPLCONFIGDIR", "/tmp/driver-drowsiness-matplotlib")
