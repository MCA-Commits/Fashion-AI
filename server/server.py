# server entry point and configuration

from pathlib import Path
import sys

from flask import Flask, jsonify, request
from flask_cors import CORS
from werkzeug.utils import secure_filename

# Project directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Import AI functions

# Flask application
app = Flask(__name__)
CORS(app)

# Upload configuration
UPLOAD_FOLDER = Path(__file__).resolve().parent / "uploads"
UPLOAD_FOLDER.mkdir(exist_ok=True)

app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# Home route
@app.get("/")
def home():
    return jsonify({
        "message": "Fashion AI Server is Running!",
        "status": "success"
    })


# Health check
@app.get("/api/health")
def health():
    return jsonify({
        "status": "Server is healthy"
    })


# Outfit recommendation API
@app.post("/api/recommend")
def recommend():
    data = request.get_json(silent=True)

    if not data:
        return jsonify({"error": "JSON data is required"}), 400

    occasion = data.get("occasion")
    style = data.get("style")

    if not occasion or not style:
        return jsonify({"error": "Occasion and style are required"}), 400

    from ai_module.model import predict_outfit

    result = predict_outfit(occasion, style)

    return jsonify(result)


# Image analysis API

# Image analysis API
@app.post("/api/analyze-image")
def analyze_image():
    if "image" not in request.files:
        return jsonify({"error": "Please upload an image"}), 400

    uploaded_file = request.files["image"]

    if uploaded_file.filename == "":
        return jsonify({"error": "No image selected"}), 400

    if not allowed_file(uploaded_file.filename):
        return jsonify({"error": "Unsupported image format"}), 400

    filename = secure_filename(uploaded_file.filename)
    image_path = UPLOAD_FOLDER / filename

    uploaded_file.save(image_path)

    from ai_module.model import predict_image

    result = predict_image(image_path)

    return jsonify(result)


# Run server
if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
