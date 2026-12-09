"""Runs noise_meter.py against fake GPIO/paho in each failure mode."""
from functools import partial

import harness

run = partial(harness.run, 'noise_meter.py')


def edges(out):
    return [int(p) for p in harness.publishes(out, 'sensor/noise/edges')]


code, out = run('healthy')
counts = edges(out)
assert code is None, f'healthy meter must keep running, exited {code}:\n{out}'
assert 'FAKE setup pull=PUD_UP' in out and 'FAKE bouncetime=None' in out, out
assert "FAKE Client('v1', 'noise_meter')" in out, out
assert 'FAKE will_set sensor/noise/status offline retain=True' in out, out
assert 'PUBLISH sensor/noise/status online RETAIN' in out, out
assert len(counts) >= 7 and all(c > 0 for c in counts), counts
print(f'healthy:      keeps running, edges/s {counts}, last will + online status set')

code, out = run('quiet')
counts = edges(out)
assert code is None and len(counts) >= 7 and set(counts) == {0}, (code, counts)
print(f'quiet:        edges/s all 0 for {len(counts)} s, no false watchdog alarm')

code, out = run('dead_events', seconds=12)
assert code == 1, f'dead edge detection must exit 1, got {code}:\n{out}'
assert 'edge detection reports nothing' in out and 'FAKE cleanup' in out
assert set(edges(out)) == {0}
print(f'dead_events:  watchdog exits 1 after {len(edges(out))} s, GPIO.cleanup called')

code, out = run('read_fails')
assert code == 1 and 'reading the pin failed' in out and 'FAKE cleanup' in out, out
print('read_fails:   poller exits 1 when the pin cannot be read')

code, out = run('healthy', seconds=4, paho1=True)
assert code is None and "FAKE Client('noise_meter',)" in out, out
print('paho 1.x:     falls back to old Client signature')
