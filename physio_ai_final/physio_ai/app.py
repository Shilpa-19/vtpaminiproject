from flask import Flask, render_template, jsonify, Response
import cv2
import threading
import time

from pose import PoseAnalyzer
from imu_reader import get_sensor_data, calibrate_open, calibrate_closed

app = Flask(__name__)

camera = None
analyzer = PoseAnalyzer()
cam_lock = threading.Lock()

state = {
    "repCount": 0,
    "phase": "down",
    "feedback": "Raise your forearm toward your shoulder.",
    "accuracy": 0,
    "angle": 0,
    "imu_angle": 0,
    "final_angle": 0,
    "landmark_status": "waiting",
    "resting": False,
    "rest_remaining": 0,

    "thumb": 0,
    "index": 0,
    "middle": 0,
    "ring": 0,
    "little": 0,
    "grip": 0,
    "hand_status": "Unknown"
}

def get_cam():
    global camera
    if camera is None or not camera.isOpened():
        camera = cv2.VideoCapture(0)
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    return camera

def gen_frames():
    while True:
        with cam_lock:
            cam = get_cam()
            ok, frame = cam.read()

        if not ok:
            time.sleep(0.05)
            continue

        frame = cv2.flip(frame, 1)

        result = analyzer.analyze(
            frame,
            state["repCount"],
            state["phase"]
        )

        camera_angle = result["angle"]

        sensor_data = get_sensor_data()

        if sensor_data:
            imu_angle = sensor_data["imu_angle"]
            thumb = sensor_data["thumb"]
            index = sensor_data["index"]
            middle = sensor_data["middle"]
            ring = sensor_data["ring"]
            little = sensor_data["little"]
            grip = sensor_data["grip"]
            hand_status = sensor_data["hand_status"]
        else:
            imu_angle = None
            thumb = index = middle = ring = little = 0
            grip = 0
            hand_status = "Unknown"

        if imu_angle is not None:
            final_angle = camera_angle
        else:
            final_angle = camera_angle

        state.update({
            "repCount": result["repCount"],
            "phase": result["phase"],
            "feedback": result["feedback"],
            "accuracy": result["accuracy"],
            "angle": camera_angle,
            "imu_angle": imu_angle if imu_angle is not None else 0,
            "final_angle": final_angle,
            "landmark_status": result["landmark_status"],
            "resting": result["resting"],
            "rest_remaining": result["rest_remaining"],

            "thumb": thumb,
            "index": index,
            "middle": middle,
            "ring": ring,
            "little": little,
            "grip": grip,
            "hand_status": hand_status
        })

        print(
            "Camera:", camera_angle,
            "IMU:", imu_angle,
            "Final:", final_angle,
            "Grip:", grip,
            "Hand:", hand_status
        )

        _, buf = cv2.imencode(
            ".jpg",
            result["annotated_frame_raw"],
            [cv2.IMWRITE_JPEG_QUALITY, 82]
        )

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" +
            buf.tobytes() +
            b"\r\n"
        )

        time.sleep(0.033)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/therapy")
def therapy():
    state.update({
        "repCount": 0,
        "phase": "down",
        "feedback": "",
        "accuracy": 0,
        "angle": 0,
        "imu_angle": 0,
        "final_angle": 0,
        "landmark_status": "waiting",
        "resting": False,
        "rest_remaining": 0,

        "thumb": 0,
        "index": 0,
        "middle": 0,
        "ring": 0,
        "little": 0,
        "grip": 0,
        "hand_status": "Unknown"
    })

    analyzer.resting = False
    return render_template("therapy.html")

@app.route("/report")
def report():
    return render_template("report.html")

@app.route("/video_feed")
def video_feed():
    return Response(
        gen_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )

@app.route("/state")
def get_state():
    return jsonify(state)

@app.route("/reset_reps", methods=["POST"])
def reset_reps():
    state.update({
        "repCount": 0,
        "phase": "down",
        "resting": False,
        "rest_remaining": 0,
        "imu_angle": 0,
        "final_angle": 0,
        "thumb": 0,
        "index": 0,
        "middle": 0,
        "ring": 0,
        "little": 0,
        "grip": 0,
        "hand_status": "Unknown"
    })
    analyzer.resting = False
    return jsonify({"ok": True})
@app.route("/calibrate_open", methods=["POST"])
def cal_open():
    value = calibrate_open()
    return jsonify({"ok": True, "open_value": value})

@app.route("/calibrate_closed", methods=["POST"])
def cal_closed():
    value = calibrate_closed()
    return jsonify({"ok": True, "closed_value": value})
    

if __name__ == "__main__":
    print("\n" + "=" * 48)
    print("  AI-Powered NeuroGlove Physiotherapy Assistant")
    print("  Open browser: http://localhost:5000")
    print("=" * 48 + "\n")

    app.run(debug=False, threaded=True)