"""Fake paho client. FAKE_PAHO=1 simulates paho-mqtt 1.x (no CallbackAPIVersion)."""
import os


class _Version:
    VERSION1, VERSION2 = 'v1', 'v2'


if os.environ.get('FAKE_PAHO') != '1':
    CallbackAPIVersion = _Version


class Client:
    def __init__(self, *args):
        self.on_connect = None
        print(f'FAKE Client{args}', flush=True)

    def will_set(self, topic, payload, qos=0, retain=False):
        print(f'FAKE will_set {topic} {payload} retain={retain}', flush=True)

    def connect_async(self, host, port):
        print(f'FAKE connect_async {host}:{port}', flush=True)

    def loop_start(self):
        if self.on_connect:
            self.on_connect(self, None, {}, 0)

    def publish(self, topic, payload, qos=0, retain=False):
        if isinstance(payload, bytes):
            payload = payload.decode()
        print(f'PUBLISH {topic} {payload}' + (' RETAIN' if retain else ''), flush=True)
