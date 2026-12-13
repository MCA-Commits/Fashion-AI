from flask import Flask, request, jsonify, session
from flask_cors import CORS
from pymongo import MongoClient
from bson import ObjectId
from dotenv import load_dotenv
from pathlib import Path
import os
import re
import secrets
import sys
from werkzeug.security import check_password_hash

# Load environment variables
load_dotenv(Path(__file__).with_name(".env"))

MONGO_URI = os.getenv("MONGO_URI")
DB_NAME = os.getenv("DB_NAME", "fashion_ai")
FRONTEND_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "FRONTEND_ORIGINS",
        "http://localhost:5500,http://127.0.0.1:5500",
    ).split(",")
    if origin.strip()
]


def get_session_secret():
    configured_secret = os.getenv("FLASK_SECRET_KEY")
    if configured_secret:
        return configured_secret

    secret_path = Path(__file__).with_name(".flask_session_secret")
    try:
        secret = secret_path.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        secret = secrets.token_urlsafe(48)
        try:
            with secret_path.open("x", encoding="utf-8") as secret_file:
                secret_file.write(secret + "\n")
        except FileExistsError:
            secret = secret_path.read_text(encoding="utf-8").strip()

    if not secret:
        raise RuntimeError("The Flask session secret file is empty.")
    return secret


# Initialize Flask
app = Flask(__name__)
app.config.update(
    SECRET_KEY=get_session_secret(),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)
CORS(app, supports_credentials=True, origins=FRONTEND_ORIGINS)

# Connect MongoDB
client = MongoClient(
    MONGO_URI,
    serverSelectionTimeoutMS=5000
)

db = client[DB_NAME]
trends_collection = db["trends"]
users_collection = db["users"]

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# HOME API
@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "Fashion AI Backend is Running!"
    })


def public_user(user):
    return {
        "name": user.get("name", ""),
        "email": user["email"],
    }


@app.route("/api/auth/login", methods=["POST"])
def login():
    if not app.config["SECRET_KEY"]:
        return jsonify({"error": "Backend session secret is not configured"}), 503

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Email and password are required"}), 400

    email = str(data.get("email", "")).strip().lower()
    password = data.get("password")
    if (
        not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
        or not isinstance(password, str)
        or not password
    ):
        return jsonify({"error": "Email and password are required"}), 400

    user = users_collection.find_one({"email": email})
    password_hash = user.get("password_hash") if user else None
    if (
        not isinstance(password_hash, str)
        or not check_password_hash(password_hash, password)
    ):
        return jsonify({"error": "Invalid email or password"}), 401

    session.clear()
    session["user_email"] = user["email"]
    return jsonify({"success": True, "user": public_user(user)}), 200


@app.route("/api/auth/session", methods=["GET"])
def auth_session():
    if not app.config["SECRET_KEY"]:
        return jsonify({"error": "Backend session secret is not configured"}), 503

    email = session.get("user_email")
    if not email:
        return jsonify({"error": "Not logged in"}), 401

    user = users_collection.find_one(
        {"email": email},
        {"_id": 0, "name": 1, "email": 1},
    )
    if not user:
        session.clear()
        return jsonify({"error": "Not logged in"}), 401

    return jsonify({"success": True, "user": public_user(user)}), 200


@app.route("/api/auth/logout", methods=["POST"])
def logout():
    if not app.config["SECRET_KEY"]:
        return jsonify({"error": "Backend session secret is not configured"}), 503

    session.clear()
    return jsonify({"success": True}), 200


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
        from ai_module.model import predict_outfit

        return jsonify({"success": True, "recommendation": predict_outfit(occasion, style)}), 200
    except (ImportError, SystemExit) as exc:
        return jsonify({"error": f"AI model dependencies are unavailable: {exc}"}), 503
    except (ValueError, FileNotFoundError) as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/ai/predict", methods=["POST"])
def ai_predict():
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", "")).strip()

    if not text:
        return jsonify({"error": "Text is required"}), 400

    try:
        from ai_module.model import predict

        return jsonify({"success": True, "prediction": predict(text)}), 200
    except (ImportError, SystemExit) as exc:
        return jsonify({"error": f"AI model dependencies are unavailable: {exc}"}), 503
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
