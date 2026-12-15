"""Flutter - camera: is someone sitting at the desk? (and, optionally, hand gestures)

Runs as its own program in the Lab 5 environment (it has OpenCV and MediaPipe)
and sends what it sees to flutter_pi.py over HTTP.

By default it only tells sitting from away:
    a face in view, or movement in the picture -> someone is at the desk
With --gestures it also reads hand gestures (slower, and less reliable in our tests):
    thumbs up -> approve the waiting task; thumbs down / middle finger -> stop the task

On the Pi:
    ~/Interactive-Lab-Hub/"Lab 5"/.venv/bin/python ~/flutter/gestures.py [--gestures] [--debug]
    --debug prints what the camera sees every second and saves it to /tmp/flutter_camera.jpg
"""
import argparse
import json
import math
import os
import time
import urllib.request

import cv2

FLUTTER = os.environ.get("FLUTTER_LOCAL", "http://127.0.0.1:8765")
TOKEN = os.environ.get("FLUTTER_TOKEN", "")
WINDOW, NEEDED = 6, 3  # a gesture counts when it shows up in 3 of the last 6 frames
COOLDOWN = 3.0         # seconds before the next gesture counts
SEEN_TIMEOUT = 3.0     # no face / hand for this long -> nobody in the seat (Flutter adds its own delay)
MOTION_TIMEOUT = 8.0   # movement in the picture counts as "still here" for this long


def post(path, data):
    request = urllib.request.Request(
        FLUTTER + path, data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json", "X-Flutter-Token": TOKEN})
    try:
        urllib.request.urlopen(request, timeout=2).read()
    except OSError as e:
        print("flutter_pi.py not reachable:", e, flush=True)


def dist(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


def classify(lm):
    """Return 'thumbs_up', 'thumbs_down', 'middle_finger' or None for 21 hand landmarks."""
    wrist = lm[0]
    palm = dist(wrist, lm[9]) or 1e-6

    def extended(tip, pip):
        return dist(lm[tip], wrist) > dist(lm[pip], wrist) * 1.15

    def folded(tip, pip):
        return dist(lm[tip], wrist) < dist(lm[pip], wrist) * 1.1

    index, middle = extended(8, 6), extended(12, 10)
    index_f, middle_f, ring_f, pinky_f = folded(8, 6), folded(12, 10), folded(16, 14), folded(20, 18)
    thumb_out = dist(lm[4], lm[5]) > 0.6 * palm and dist(lm[4], wrist) > dist(lm[3], wrist)

    if middle and index_f and ring_f and pinky_f:
        return "middle_finger"
    if thumb_out and index_f and middle_f and ring_f and pinky_f:
        rise = lm[2].y - lm[4].y          # image y grows downwards
        if rise > 0.4 * palm:
            return "thumbs_up"
        if rise < -0.4 * palm:
            return "thumbs_down"
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--debug", action="store_true")
    parser.add_argument("--gestures", action="store_true", help="also read hand gestures")
    args = parser.parse_args()

    cap = cv2.VideoCapture(args.camera)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)     # bigger frames: the hand is easier to find
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    hands = None
    if args.gestures:
        import mediapipe as mp
        hands = mp.solutions.hands.Hands(max_num_hands=1, model_complexity=1,
                                         min_detection_confidence=0.4, min_tracking_confidence=0.4)
    # MediaPipe's face detector doesn't load on the Pi's build, so OpenCV's classic one finds faces.
    faces = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

    recent, cooldown_until = [], 0.0
    snapshot = "/tmp/flutter_camera.jpg"
    last_seen, present, last_report, last_debug = time.time(), None, 0.0, 0.0
    last_moved, previous = time.time(), None
    print("camera started", flush=True)
    while True:
        ok, frame = cap.read()
        if not ok:
            print("camera read failed, retrying", flush=True)
            time.sleep(1)
            continue
        now = time.time()
        gesture, hand_seen = None, False
        if hands:
            hand = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            if hand.multi_hand_landmarks:
                hand_seen = True
                gesture = classify(hand.multi_hand_landmarks[0].landmark)
                last_seen = now
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        face_seen = len(faces.detectMultiScale(gray, scaleFactor=1.2, minNeighbors=4, minSize=(40, 40))) > 0
        if face_seen:
            last_seen = now

        # Movement: compare a small blurred copy with the previous frame.
        small = cv2.GaussianBlur(cv2.resize(gray, (160, 120)), (5, 5), 0)
        if previous is not None:
            changed = cv2.countNonZero(cv2.threshold(cv2.absdiff(small, previous), 25, 255,
                                                     cv2.THRESH_BINARY)[1])
            if changed > 0.01 * small.size:
                last_moved = now
        previous = small

        recent = (recent + [gesture])[-WINDOW:]
        if gesture and recent.count(gesture) >= NEEDED and now >= cooldown_until:   # holding it repeats every COOLDOWN
            print("gesture:", gesture, flush=True)
            post("/gesture", {"gesture": gesture})
            cooldown_until = now + COOLDOWN

        seen = now - last_seen < SEEN_TIMEOUT or now - last_moved < MOTION_TIMEOUT
        if seen != present or now - last_report > 10:
            present, last_report = seen, now
            post("/presence", {"present": present})
        if args.debug and now - last_debug > 1:
            last_debug = now
            print(f"face={face_seen} moving={now - last_moved < 1} hand={hand_seen} "
                  f"gesture={gesture} present={seen}", flush=True)
            cv2.imwrite(snapshot, frame)          # what the camera sees, for checking the framing
        time.sleep(0.05)


if __name__ == "__main__":
    main()
