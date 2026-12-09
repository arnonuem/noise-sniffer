"""Counts the level changes (edges) of the sound sensor per second and publishes them via MQTT.

0 = quiet, higher = louder or longer noise. Successor of noise_sniffer.py and its 30-entry window.

Topics:
  sensor/noise/edges   number of edges in the last second, published every second
  sensor/noise/status  'online' / 'offline', retained. The broker publishes 'offline' by itself
                       (MQTT last will) if this script or the Pi dies.
"""
import os
import threading
import time

import paho.mqtt.client as mqtt
import RPi.GPIO as GPIO

PIN = 17  # BCM numbering = physical pin 11
BROKER_HOST = '192.168.178.2'
BROKER_PORT = 1883
EDGES_TOPIC = 'sensor/noise/edges'
STATUS_TOPIC = 'sensor/noise/status'

# Watchdog: the edge detection runs in a thread inside RPi.GPIO. If it dies, edges stay 0 forever, which looks
# exactly like a quiet room. A poller therefore reads the pin directly. If it sees the level change for
# WATCHDOG_SECONDS seconds while no edges are reported, or the pin cannot be read, the script exits with code 1
# and supervisor restarts it.
POLL_INTERVAL_SECONDS = 0.005
WATCHDOG_SECONDS = 5

lock = threading.Lock()  # the counters are shared by the RPi.GPIO thread, the poller and the main loop
edge_count = 0
poll_count = 0


def on_edge(channel):
    global edge_count
    with lock:
        edge_count += 1


def take_counts():
    """Returns (edges, polled level changes) since the last call and resets both."""
    global edge_count, poll_count
    with lock:
        counts = edge_count, poll_count
        edge_count = poll_count = 0
    return counts


def restart(reason):
    print('watchdog: ' + reason + ' - exiting so supervisor restarts the noise meter', flush=True)
    try:
        GPIO.cleanup()  # otherwise the next start may fail to add the edge detection
    finally:
        os._exit(1)


def poll_pin():
    global poll_count
    try:
        last_level = GPIO.input(PIN)
        while True:
            time.sleep(POLL_INTERVAL_SECONDS)
            level = GPIO.input(PIN)
            if level != last_level:
                with lock:
                    poll_count += 1
                last_level = level
    except Exception as e:
        restart('reading the pin failed: ' + repr(e))


def on_connect(client, userdata, flags, rc):
    print('connected to MQTT broker, rc=' + str(rc), flush=True)
    client.publish(STATUS_TOPIC, 'online', qos=1, retain=True)


def create_mqtt_client():
    try:
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1, 'noise_meter')  # paho-mqtt >= 2.0
    except AttributeError:
        client = mqtt.Client('noise_meter')  # paho-mqtt 1.x
    client.on_connect = on_connect
    client.will_set(STATUS_TOPIC, 'offline', qos=1, retain=True)
    client.connect_async(BROKER_HOST, BROKER_PORT)  # keeps retrying if the broker is down
    client.loop_start()
    return client


def main():
    GPIO.setmode(GPIO.BCM)
    # The pull-up keeps the pin at a defined level (= quiet) if a wire is loose, instead of floating.
    GPIO.setup(PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
    GPIO.add_event_detect(PIN, GPIO.BOTH)  # no bouncetime: every edge counts
    GPIO.add_event_callback(PIN, on_edge)
    threading.Thread(target=poll_pin, daemon=True).start()
    client = create_mqtt_client()

    dead_seconds = 0
    next_tick = time.monotonic()
    while True:
        next_tick += 1  # fixed 1 s grid, so the count always covers one second
        time.sleep(max(0.0, next_tick - time.monotonic()))
        edges, polled = take_counts()
        client.publish(EDGES_TOPIC, str(edges), qos=0)
        if edges:
            dead_seconds = 0
        elif polled:
            dead_seconds += 1
            if dead_seconds >= WATCHDOG_SECONDS:
                restart('pin level changes but the edge detection reports nothing')


if __name__ == '__main__':
    main()
