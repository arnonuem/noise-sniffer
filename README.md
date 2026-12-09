# noise_meter.py (recommended)
Counts the level changes (edges) of the sound sensor on GPIO17 (physical pin 11) per second and publishes the number every second:

| Topic | Payload |
|---|---|
| `sensor/noise/edges` | edges in the last second, `0` = quiet |
| `sensor/noise/status` | `online` / `offline`, retained. `offline` is published by the broker itself (MQTT last will) if the script or the Pi dies |

Unlike the 30-entry window of `noise_sniffer.py`, a frozen sniffer can no longer be mistaken for a quiet room, and loudness is not capped at 30 events per second. It has the same watchdog as `noise_sniffer.py` (see below).

Supervisor config `/etc/supervisor/conf.d/noise-sniffer.conf`:
```
[program:noisesniffer]
command = /usr/bin/python3 /home/someuser/noise-sniffer/noise_meter.py
directory = /home/someuser/noise-sniffer
user = someuser
environment=HOME="/home/someuser", USER="someuser"
autorestart=true
```
Only run one of `noise_meter.py` and `noise_sniffer.py` at a time, both use GPIO17.

# What is this?
A python script that is listening to a GPIO pin of a RPI.
Attached is a simple microphone which just returns a 1 if there is no noise and a 0 if there is a noise.

The data is collected in a sort of sliding window of like 30 entries. It sort of looks like `111111111111001111110000111111111...`

This data is directly published to an MQTT broker (https://nanomq.io) to the topic `sensor/noise` using paho-mqtt.

Note: entries are only appended when the pin changes level, the window is republished every second even if nothing changed. So consumers should look at whether the window changes, not at its 0/1 content.

## Watchdog
The edge detection runs in a thread inside RPi.GPIO. If it dies, the script would keep publishing a frozen window, which looks exactly like a quiet room. A poller therefore reads the pin directly every 5 ms. If it sees the level change for `WATCHDOG_SECONDS` active seconds while the edge detection reports nothing, or if reading the pin fails, the script calls `GPIO.cleanup()` and exits with code 1, so supervisor restarts it.

## Tests
Run without a Raspberry Pi or broker (uses fake `RPi.GPIO` and `paho` modules):
```
python3 tests/run_tests.py
```

# Installation
Clone the repo. Have Python 3 installed as well as the Paho MQTT dependency.
```
sudo pip3 install paho-mqtt
```

# Post installation
Supervisord is used to permanently run the python script in background.
Create a config file which is located at `/etc/supervisor/conf.d/noise-sniffer.conf`.

Add the following content:
```
[program:noisesniffer]
command = /usr/bin/python3 /home/someuser/noise-sniffer/noise_sniffer.py
directory = /home/someuser/noise-sniffer
user = someuser
environment=HOME="/home/someuser", USER="someuser"
autorestart=true
```
`autorestart=true` makes supervisor restart the script after the watchdog exits it.

# Start system service
`sudo supervisorctl start noisesniffer`

# Stop system service
`sudo supervisorctl stop noisesniffer`

# Running the app manually
> python3 noise_sniffer.py

# Deprecation
The `noise_sniffer_flask.py` is deprecated and not longer used.
