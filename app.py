from flask import Flask, render_template, request, jsonify, send_from_directory
from datetime import datetime
import os

app = Flask(__name__)

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

events = []

@app.route("/")
def index():
    return render_template("index.html", events=list(reversed(events)))

@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(UPLOAD_DIR, filename)

@app.route("/event", methods=["POST"])
def event():
    label = request.form.get("label", "unknown")
    score = request.form.get("score", "0")
    image = request.files.get("image")

    saved_name = ""
    if image:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        original = image.filename if image.filename else "event.jpg"
        ext = os.path.splitext(original)[1] or ".jpg"
        saved_name = f"{label}_{timestamp}{ext}"
        image.save(os.path.join(UPLOAD_DIR, saved_name))

    item = {
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "label": label,
        "score": score,
        "image": saved_name
    }

    events.append(item)
    return jsonify({"status": "ok", "event": item})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)