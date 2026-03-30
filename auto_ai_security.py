import cv2
import time
import threading
import requests
from flask import Flask, Response
from picamera2 import Picamera2

CORAL_URL = "http://YOUR_CORAL_IP:5000/detect"
VIM3_URL = "http://YOUR_VIM3_IP:5000/event"

FRAME_WIDTH = 640
FRAME_HEIGHT = 480
MOTION_THRESHOLD = 150000
DETECTION_COOLDOWN = 3.0

app = Flask(__name__)

picam2 = Picamera2()
picam2.configure(
    picam2.create_preview_configuration(
        main={"size": (FRAME_WIDTH, FRAME_HEIGHT)}
    )
)
picam2.start()

time.sleep(2)

latest_frame = None
previous_gray = None
last_detection_time = 0.0
frame_lock = threading.Lock()


def send_to_coral(frame):
    cv2.imwrite("frame.jpg", frame)
    try:
        with open("frame.jpg", "rb") as f:
            r = requests.post(CORAL_URL, files={"image": f}, timeout=10)
        return r.json()
    except Exception as e:
        print(f"Coral connection failed: {e}")
        return None


def send_event_to_vim3(score, image_path="frame.jpg"):
    try:
        with open(image_path, "rb") as f:
            requests.post(
                VIM3_URL,
                data={
                    "label": "person",
                    "score": str(score)
                },
                files={"image": f},
                timeout=10
            )
        print("Event sent to VIM3 dashboard")
    except Exception as e:
        print(f"Failed to send event to VIM3: {e}")


def camera_worker():
    global latest_frame, previous_gray, last_detection_time

    while True:
        frame = picam2.capture_array()

        if frame is None:
            time.sleep(0.1)
            continue

        if len(frame.shape) == 3 and frame.shape[2] == 4:
            frame_bgr = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
        else:
            frame_bgr = frame

        with frame_lock:
            latest_frame = frame_bgr.copy()

        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)

        if previous_gray is None:
            previous_gray = gray
            time.sleep(0.1)
            continue

        diff = cv2.absdiff(previous_gray, gray)
        thresh = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)[1]
        motion_value = thresh.sum()

        if motion_value > MOTION_THRESHOLD:
            now = time.time()
            if now - last_detection_time >= DETECTION_COOLDOWN:
                print("Motion detected")

                result = send_to_coral(frame_bgr)

                if result and "detections" in result:
                    for d in result["detections"]:
                        if d.get("label") == "person":
                            score = d.get("score", 0)
                            print(f"PERSON DETECTED: {score}")
                            cv2.imwrite("frame.jpg", frame_bgr)
                            send_event_to_vim3(score, "frame.jpg")
                            break

                last_detection_time = now

        previous_gray = gray
        time.sleep(0.1)


def generate():
    while True:
        with frame_lock:
            frame = None if latest_frame is None else latest_frame.copy()

        if frame is None:
            time.sleep(0.05)
            continue

        ret, buffer = cv2.imencode(".jpg", frame)
        if not ret:
            time.sleep(0.05)
            continue

        jpg = buffer.tobytes()
        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" + jpg + b"\r\n"
        )


@app.route("/video")
def video_feed():
    return Response(
        generate(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


if __name__ == "__main__":
    worker = threading.Thread(target=camera_worker, daemon=True)
    worker.start()
    app.run(host="0.0.0.0", port=8080, threaded=True)