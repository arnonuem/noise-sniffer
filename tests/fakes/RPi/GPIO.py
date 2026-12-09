"""Fake RPi.GPIO. FAKE_MODE: healthy | dead_events | quiet | read_fails."""
import os
import random
import threading
import time

BCM, IN, BOTH, PUD_UP = 'BCM', 'IN', 'BOTH', 'PUD_UP'
RPI_INFO = {'TYPE': 'fake'}
MODE = os.environ['FAKE_MODE']
_level = 1
_callbacks = []


def setmode(mode):
    pass


def setup(channel, direction, pull_up_down=None):
    print(f'FAKE setup pull={pull_up_down}', flush=True)


def input(channel):
    if MODE == 'read_fails' and time.monotonic() - _start > 1:
        raise RuntimeError('channel unexported')
    return _level


def add_event_detect(channel, edge, bouncetime=None):
    print(f'FAKE bouncetime={bouncetime}', flush=True)


def add_event_callback(channel, cb):
    _callbacks.append(cb)


def cleanup():
    print('FAKE cleanup', flush=True)


def _noise():
    """Toggles the pin irregularly like the sound sensor during noise.

    Like on the real sensor, short pulses can be over before the callback reads the level."""
    global _level
    while MODE in ('healthy', 'dead_events'):
        time.sleep(random.uniform(0.02, 0.1))
        _level ^= 1
        if random.random() < 0.4:
            _level ^= 1  # pulse already over when the callback reads it
        if MODE == 'healthy':
            for cb in _callbacks:
                cb(17)


_start = time.monotonic()
threading.Thread(target=_noise, daemon=True).start()
