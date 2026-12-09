"""Fake paho client. FAKE_PAHO=1 simulates paho-mqtt 1.x (no CallbackAPIVersion)."""
import os


class _Version:
    VERSION1, VERSION2 = 'v1', 'v2'


if os.environ.get('FAKE_PAHO') != '1':
    CallbackAPIVersion = _Version


class Client:
    def __init__(self, *args):
        print(f'FAKE Client{args}', flush=True)

    def connect_async(self, host, port):
        print(f'FAKE connect_async {host}:{port}', flush=True)

    def loop_start(self):
        pass

    def publish(self, topic, payload, qos):
        print(f'PUBLISH {topic} {payload.decode()}', flush=True)
