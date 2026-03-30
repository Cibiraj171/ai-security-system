from flask import Flask, request, jsonify
from PIL import Image
from pycoral.adapters import common, detect
from pycoral.utils.edgetpu import make_interpreter
import os

app = Flask(__name__)

MODEL = "/usr/share/edgetpudemo/mobilenet_ssd_v1_coco_quant_postprocess_edgetpu.tflite"
LABELS = "/usr/share/edgetpudemo/coco_labels.txt"
IMAGE_PATH = "/home/mendel/ai_server/frame.jpg"


def load_labels(path):
    labels = {}
    with open(path, "r") as f:
        for line in f:
            parts = line.strip().split(maxsplit=1)
            if len(parts) == 2:
                idx, label = parts
                labels[int(idx)] = label
            elif len(parts) == 1:
                labels[len(labels)] = parts[0]
    return labels


labels = load_labels(LABELS)
interpreter = make_interpreter(MODEL)
interpreter.allocate_tensors()


@app.route("/detect", methods=["POST"])
def run_detect():
    if "image" not in request.files:
        return jsonify({"error": "No image uploaded"}), 400

    image_file = request.files["image"]
    image_file.save(IMAGE_PATH)

    image = Image.open(IMAGE_PATH).convert("RGB")
    _, scale = common.set_resized_input(
        interpreter,
        image.size,
        lambda size: image.resize(size, Image.LANCZOS)
    )

    interpreter.invoke()
    objs = detect.get_objects(interpreter, score_threshold=0.5, image_scale=scale)

    results = []
    for obj in objs:
        bbox = obj.bbox
        results.append({
            "id": int(obj.id),
            "label": labels.get(obj.id, str(obj.id)),
            "score": float(obj.score),
            "bbox": {
                "xmin": float(bbox.xmin),
                "ymin": float(bbox.ymin),
                "xmax": float(bbox.xmax),
                "ymax": float(bbox.ymax),
            }
        })

    return jsonify({
        "count": len(results),
        "detections": results
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)