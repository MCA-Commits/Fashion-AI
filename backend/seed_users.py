import json
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient
from werkzeug.security import generate_password_hash


BACKEND_DIR = Path(__file__).resolve().parent


def main():
    load_dotenv(BACKEND_DIR / ".env")
    mongo_uri = os.getenv("MONGO_URI")
    if not mongo_uri:
        raise SystemExit("Set MONGO_URI in backend/.env before seeding users.")

    profiles = json.loads((BACKEND_DIR / "users.json").read_text(encoding="utf-8"))
    if not isinstance(profiles, list) or not profiles:
        raise ValueError("users.json must contain a non-empty list of users.")

    normalized_emails = []
    for profile in profiles:
        if not isinstance(profile, dict):
            raise ValueError("Each user must be a JSON object.")
        name = str(profile.get("name", "")).strip()
        email = str(profile.get("email", "")).strip().lower()
        if not name or "@" not in email:
            raise ValueError("Every user must have a name and a valid email address.")
        profile["name"] = name
        profile["email"] = email
        normalized_emails.append(email)

    if len(set(normalized_emails)) != len(normalized_emails):
        raise ValueError("users.json contains duplicate email addresses.")

    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
    try:
        client.admin.command("ping")
        users_collection = client[os.getenv("DB_NAME", "fashion_ai")]["users"]
        users_collection.create_index("email", unique=True)

        for profile in profiles:
            if users_collection.find_one({"email": profile["email"]}, {"_id": 1}):
                print("Already exists; skipped:", profile["email"])
                continue

            password = secrets.token_urlsafe(18)
            users_collection.insert_one({
                **profile,
                "password_hash": generate_password_hash(password),
            })
            print(f"Initial password for {profile['email']}: {password}")
    finally:
        client.close()


if __name__ == "__main__":
    main()
