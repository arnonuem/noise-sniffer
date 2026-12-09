#
# Using MQTT
#

import os
import threading
import RPi.GPIO as GPIO
import time
import paho.mqtt.client as mqtt

# GPIO STUFF
print(GPIO.RPI_INFO)

#GPIO SETUP
channel = 17
GPIO.setmode(GPIO.BCM)
# The pull-up keeps the pin at a defined level (= quiet) if a wire is loose, instead of floating and flickering.
GPIO.setup(channel, GPIO.IN, pull_up_down=GPIO.PUD_UP)

pinValue = 0
dataStream = []
# dataStream and the counters are shared between the RPi.GPIO event thread, the poller and the main loop.
lock = threading.Lock()
edgeCount = 0  # edges reported by the event detection since the last check
pollCount = 0  # level changes seen by the watchdog poller since the last check

def onPinChange(channel):
	global edgeCount
	pinValue = GPIO.input(channel)
	with lock:
		edgeCount += 1
		if pinValue:
			dataStream.append(pinValue)
			if len(dataStream) > 30:
				dataStream.pop(0)
#		print("Noise detected! " + str(pinValue))
		else:
			dataStream.append(pinValue)
			if len(dataStream) > 30:
				dataStream.pop(0)
#		print("Noise detected!" + str(pinValue))

# inform when pin goes HIGH or LOW
# bouncetime 20 ms instead of 300 ms: lets up to ~50 edges/s through instead of ~3, so quiet sounds are not swallowed.
GPIO.add_event_detect(channel, GPIO.BOTH, bouncetime=20)

# assign callback function to be called when pin state changes
GPIO.add_event_callback(channel, onPinChange)


# WATCHDOG
# The event detection runs in a thread inside RPi.GPIO. If it dies, the main loop keeps publishing a frozen
# window forever, which looks exactly like a quiet room. The poller reads the pin directly; if it sees the level
# change while the event detection reports nothing, the event detection is dead. The process then exits with
# code 1 and supervisor restarts it (supervisor's default autorestart=unexpected restarts on exit code 1).
POLL_INTERVAL_SECONDS = 0.005
WATCHDOG_SECONDS = 5  # active seconds without any reported edge before restarting

def restart(reason):
	print("watchdog: " + reason + " - exiting so supervisor restarts the sniffer", flush=True)
	try:
		GPIO.cleanup()  # otherwise the next start may fail to add the edge detection
	finally:
		os._exit(1)

def pollPin():
	global pollCount
	try:
		lastLevel = GPIO.input(channel)
		while True:
			time.sleep(POLL_INTERVAL_SECONDS)
			level = GPIO.input(channel)
			if level != lastLevel:
				with lock:
					pollCount += 1
				lastLevel = level
	except Exception as e:
		restart("reading the pin failed: " + repr(e))

threading.Thread(target=pollPin, daemon=True).start()


# MQTT STUFF

#def on_publish(client, userdata, mid):
#    print("message sent")


try:
    mqttClient = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1, "noise_sensor")  # paho-mqtt >= 2.0
except AttributeError:
    mqttClient = mqtt.Client("noise_sensor")  # paho-mqtt 1.x
#mqttClient.on_publish = on_publish
# connect_async: does not crash if the broker is down at startup, loop_start() keeps retrying
mqttClient.connect_async('192.168.178.2', 1883)
# start a new thread
mqttClient.loop_start()

# Why use msg.encode('utf-8') here
# MQTT is a binary based protocol where the control elements are binary bytes and not text strings.
# Topic names, Client ID, Usernames and Passwords are encoded as stream of bytes using UTF-8.
# QOS: 
#   0 = message is delivered once at maximum (no checks)
#   1 = message is delivered once at minimum (using check where receiver has to acknowledge)
#   2 = message is delivered exactly once (highest quality more checks)
deadSeconds = 0
while True:
    with lock:
        payload = ''.join(map(str, dataStream))
        edges, polled = edgeCount, pollCount
        edgeCount = pollCount = 0
#    info = mqttClient.publish(
    mqttClient.publish(
        topic='sensor/noise',
        payload=payload.encode('utf-8'),
        qos=0, 
    )
    if edges:
        deadSeconds = 0
    elif polled:
        deadSeconds += 1
        if deadSeconds >= WATCHDOG_SECONDS:
            restart("pin level changes but the event detection reports nothing")
    # Because published() is not synchronous,
    # it returns false while he is not aware of delivery that's why calling wait_for_publish() is mandatory.
#    info.wait_for_publish()
#    print(info.is_published())
    time.sleep(1)
    