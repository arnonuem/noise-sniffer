"""Runs a sniffer script as subprocess against the fake RPi.GPIO and paho modules in tests/fakes."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, '..')


def run(script, mode, seconds=9, paho1=False):
    """Returns (exit code or None if still running after `seconds`, combined output).

    mode: healthy | dead_events | quiet | read_fails (see fakes/RPi/GPIO.py)
    """
    env = dict(os.environ, FAKE_MODE=mode, PYTHONPATH=os.path.join(HERE, 'fakes'), PYTHONUNBUFFERED='1')
    if paho1:
        env['FAKE_PAHO'] = '1'
    try:
        p = subprocess.run([sys.executable, os.path.join(REPO, script)], env=env,
                           capture_output=True, text=True, timeout=seconds)
        return p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired as e:
        return None, (e.stdout or b'').decode() + (e.stderr or b'').decode()


def publishes(out, topic):
    prefix = f'PUBLISH {topic} '
    return [line[len(prefix):] for line in out.splitlines() if line.startswith(prefix)]
