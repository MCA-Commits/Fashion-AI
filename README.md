# Fashion-AI

Fashion-AI is a personalized fashion discovery and outfit recommendation platform. It helps users explore suitable outfits based on occasions, personal style, personality, celebrity inspiration, and current fashion trends.

**Live deployment:** https://fashion-ui-rosy.vercel.app

## Overview

The platform provides a simple, responsive web interface with curated outfit suggestions and AI-powered occasion-style recommendations. Saved favorites are managed locally in the browser.

## Features

- Occasion-based outfit recommendations
- Personality and celebrity-inspired styling
- Modern and trending fashion collections
- Favorite outfit saving and removal
- Local text-based AI outfit classification
- Optional image classification module
- MongoDB integration for fashion trend data
- Public deployment through Vercel

## Application Modules

| Module | Description |
|---|---|
| Home | Introduces Fashion-AI and provides navigation to the application modules |
| Personality and Celebrity Style | Recommends looks based on personality and celebrity-inspired aesthetics |
| Occasion-Based Recommendation | Suggests outfits for college, parties, weddings, interviews, and festivals |
| Trending Fashion | Displays popular fashion styles and outfit collections |
| Favorites | Allows users to save, view, and remove their favorite outfit ideas |

## Technology Stack

- **Frontend:** HTML5, CSS3, JavaScript
- **Backend:** Python, Flask
- **Database:** MongoDB Atlas
- **AI/ML:** Scikit-learn
- **Text Features:** TF-IDF
- **Classification Model:** Linear Support Vector Machine (`LinearSVC`)
- **Deployment:** Vercel

## AI Model

The text-based model predicts an occasion-style outfit combination.

- Model file: `ai_module/fashion_model.pkl`
- Algorithm: `LinearSVC`
- Feature extraction: `TfidfVectorizer`
- N-grams: 1–2 words
- Maximum features: 20,000
- Supported occasions: College, party, wedding, interview, and festival
- Supported styles: Casual, western, traditional, formal, and trendy
- Starter training accuracy: 100%

### How It Works

1. The user selects an occasion and style.
2. The frontend sends them to `/api/ai/recommend`.
3. Flask creates a natural-language AI query.
4. TF-IDF converts the query into numeric features.
5. `LinearSVC` predicts the outfit combination.
6. The API returns the matching outfit name, description, and 2026 trend context.

An optional image classification module is included in `ai_module/model.py`. It requires an image dataset and a separately trained `fashion_image_model.pkl` file.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Health message |
| GET | `/api/trends` | Retrieve fashion trends |
| POST | `/api/trends` | Add a fashion trend |
| PUT | `/api/trends/<trend_id>` | Update a fashion trend |
| POST | `/api/ai/recommend` | Recommend an outfit for an occasion and style |
| POST | `/api/ai/predict` | Predict a category from text |

## Project Structure

```text
fashion-ui/
├── ai_module/
│   ├── model.py
│   ├── fashion_model.pkl
│   └── README.md
├── backend/
│   ├── app.py
│   ├── requirements.txt
│   └── .env
├── frontend/
│   └── index.html
├── server/
│   └── server.py
├── api/
│   └── index.py
├── requirements.txt
├── vercel.json
└── README.md
```

## Local Setup

### 1. Create and activate a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
pip install Flask flask-cors pymongo python-dotenv scikit-learn pillow
```

### 3. Configure MongoDB

Create `backend/.env`:

```env
MONGO_URI=your_mongodb_connection_string
DB_NAME=fashion_ai
```

MongoDB is optional for the frontend and AI recommendation API. The backend can run in offline mode when MongoDB is unavailable.

### 4. Train the text model

```bash
python ai_module/model.py train
```

### 5. Start the backend

```bash
python backend/app.py
```

Backend URL: `http://127.0.0.1:5000`

### 6. Start the frontend

```bash
python -m http.server 8000 --directory frontend
```

Website URL: `http://127.0.0.1:8000`

## Deployment

The public website is deployed on Vercel. Flask routes are exposed through `api/index.py`, and static frontend files are served from `frontend/`.

Vercel environment variables should include:

```text
MONGO_URI
DB_NAME
```

## Team Modules

- Team members: 10, 67, 93, 104
- Home page and navigation
- Personality and celebrity style module
- Occasion-based outfit recommendation module
- Trending fashion module
- Favorites management module

## Completed Work

- Built a complete responsive fashion recommendation interface
- Implemented multiple outfit recommendation modules
- Added browser-based favorites management
- Trained and integrated a local LinearSVC AI model
- Created Flask REST APIs for AI recommendations and fashion trends
- Added MongoDB integration and offline fallback support
- Prepared Vercel serverless deployment configuration
- Deployed the project to a public Vercel URL
