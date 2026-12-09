"""Runs noise_sniffer.py (legacy 30-entry window) against fake GPIO/paho in each failure mode."""
from functools import partial

import harness

run = partial(harness.run, 'noise_sniffer.py')


def publishes(out):
    return harness.publishes(out, 'sensor/noise')


code, out = run('healthy')
pubs = publishes(out)
assert code is None, f'healthy sniffer must keep running, exited {code}:\n{out}'
assert 'FAKE setup pull=PUD_UP' in out and 'FAKE bouncetime=20' in out
assert "FAKE Client('v1', 'noise_sensor')" in out, out
assert len(pubs) >= 7 and len(set(pubs)) > 3, pubs
print(f'healthy:      keeps running, {len(pubs)} publishes, window changes, pull-up + bouncetime 20 set')

code, out = run('dead_events', seconds=12)
assert code == 1, f'dead event detection must exit 1, got {code}:\n{out}'
assert 'event detection reports nothing' in out and 'FAKE cleanup' in out
assert len(set(publishes(out))) <= 1, 'window must have been frozen'
print(f'dead_events:  watchdog exits 1 after {len(publishes(out))} s, GPIO.cleanup called')

code, out = run('quiet')
assert code is None, f'quiet room must not trigger the watchdog, exited {code}:\n{out}'
print(f'quiet:        no false watchdog alarm in {len(publishes(out))} s')

code, out = run('read_fails')
assert code == 1 and 'reading the pin failed' in out and 'FAKE cleanup' in out, out
print('read_fails:   poller exits 1 when the pin cannot be read')

code, out = run('healthy', seconds=4, paho1=True)
assert code is None and "FAKE Client('noise_sensor',)" in out, out
print('paho 1.x:     falls back to old Client signature')
