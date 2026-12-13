from flask import Flask, request, jsonify
from flask_cors import CORS
from pymongo import MongoClient
from bson import ObjectId
from dotenv import load_dotenv
from pathlib import Path
import os
import sys

# Load environment variables
load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
DB_NAME = os.getenv("DB_NAME", "fashion_ai")

# Initialize Flask
app = Flask(__name__)
CORS(app)

# Connect MongoDB
client = MongoClient(
    MONGO_URI,
    serverSelectionTimeoutMS=5000
)

db = client[DB_NAME]
trends_collection = db["trends"]

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from ai_module.model import predict, predict_outfit


# HOME API
@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "Fashion AI Backend is Running!"
    })


# GET API - Retrieve all fashion trends
@app.route("/api/trends", methods=["GET"])
def get_trends():

    trends = list(
        trends_collection.find({}, {"_id": 0})
    )

    return jsonify({
        "message": "Trending Fashion API is Working!",
        "trends": trends
    }), 200


# POST API - Add a new fashion trend
@app.route("/api/trends", methods=["POST"])
def add_trend():

    data = request.get_json(silent=True)

    if not data or not data.get("name"):
        return jsonify({
            "error": "Trend name is required"
        }), 400

    trend = {
        "name": data.get("name"),
        "category": data.get("category", ""),
        "aesthetic": data.get("aesthetic", ""),
        "description": data.get("description", ""),
        "image": data.get("image", ""),
        "popularity": data.get("popularity", 0)
    }

    result = trends_collection.insert_one(trend)

    return jsonify({
        "success": True,
        "message": "Trend added successfully",
        "id": str(result.inserted_id)
    }), 201


# PUT API - Update an existing fashion trend
@app.route("/api/trends/<trend_id>", methods=["PUT"])
def update_trend(trend_id):

    if not ObjectId.is_valid(trend_id):
        return jsonify({
            "error": "Invalid trend ID"
        }), 400

    data = request.get_json(silent=True)

    if not data:
        return jsonify({
            "error": "No update data provided"
        }), 400

    allowed_fields = [
        "name",
        "category",
        "aesthetic",
        "description",
        "image",
        "popularity"
    ]

    update_data = {
        key: data[key]
        for key in allowed_fields
        if key in data
    }

    if not update_data:
        return jsonify({
            "error": "No valid fields to update"
        }), 400

    result = trends_collection.update_one(
        {"_id": ObjectId(trend_id)},
        {"$set": update_data}
    )

    if result.matched_count == 0:
        return jsonify({
            "error": "Trend not found"
        }), 404

    return jsonify({
        "success": True,
        "message": "Trend updated successfully"
    }), 200


@app.route("/api/ai/recommend", methods=["POST"])
def ai_recommend():
    data = request.get_json(silent=True) or {}
    occasion = str(data.get("occasion", "")).strip().lower()
    style = str(data.get("style", "")).strip().lower()

    if not occasion or not style:
        return jsonify({"error": "Occasion and style are required"}), 400

    try:
        return jsonify({"success": True, "recommendation": predict_outfit(occasion, style)}), 200
    except (ValueError, FileNotFoundError) as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/ai/predict", methods=["POST"])
def ai_predict():
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", "")).strip()

    if not text:
        return jsonify({"error": "Text is required"}), 400

    try:
        return jsonify({"success": True, "prediction": predict(text)}), 200
    except (ValueError, FileNotFoundError) as exc:
        return jsonify({"error": str(exc)}), 400


# START SERVER
if __name__ == "__main__":

    try:
        client.admin.command("ping")
        print("MongoDB Connected Successfully!")
    except Exception as e:
        print("MongoDB Connection Failed:", e)
        print("Starting backend in offline mode; database APIs will return an unavailable response.")

    print("Fashion AI Backend Starting...")

    app.run(
        debug=True,
        use_reloader=False,
        port=5000
    )
