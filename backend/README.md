# Backend Module

## Purpose

The backend module provides Flask REST APIs for Fashion-AI health checks, MongoDB trend operations, and AI recommendations.

## Use Cases

- Check whether the backend is running
- Retrieve or create fashion trends
- Update an existing trend
- Recommend an outfit using the AI model
- Predict a text category

## Main Components

- `app.py`: Flask application and API routes
- `.env`: MongoDB environment variables
- `requirements.txt`: Python dependencies

## API Documentation

### Health Check

```http
GET /
```

Output:

```json
{"message":"Fashion AI Backend is Running!"}
```

### AI Recommendation

```http
POST /api/ai/recommend
Content-Type: application/json
```

Input:

```json
{"occasion":"party","style":"western"}
```

Output:

```json
{
  "success": true,
  "recommendation": {
    "name": "Glam Western Look",
    "description": "A chic dress with elegant jewelry and metallic accents.",
    "occasion": "party",
    "style": "western"
  }
}
```

### Text Prediction

```http
POST /api/ai/predict
Content-Type: application/json
```

Input:

```json
{"text":"wedding dress with elegant jewelry"}
```

### Trend APIs

```http
GET /api/trends
POST /api/trends
PUT /api/trends/<trend_id>
```

## Run Locally

```bash
pip install -r backend/requirements.txt
python backend/app.py
```

The backend runs on `http://127.0.0.1:5000`.

## Environment Variables

```env
MONGO_URI=your_mongodb_connection_string
DB_NAME=fashion_ai
```

## Test Cases

| ID | Input or Action | Expected Result |
|---|---|---|
| BE-01 | GET `/` | `200` health response |
| BE-02 | Valid AI recommendation request | `200` and recommendation JSON |
| BE-03 | Missing AI fields | `400` validation response |
| BE-04 | Invalid AI values | `400` validation response |
| BE-05 | Empty prediction text | `400` validation response |
| BE-06 | GET trends | Trend list or empty list |
| BE-07 | POST trend with name | `201` and inserted ID |
| BE-08 | POST trend without name | `400` error |
| BE-09 | PUT with invalid ObjectId | `400` error |
| BE-10 | PUT with unknown valid ObjectId | `404` error |
| BE-11 | PUT with empty update body | `400` error |

## Edge Cases

- MongoDB URI missing or unreachable
- MongoDB authentication failure
- Invalid ObjectId
- Missing JSON body
- Unknown trend ID
- Empty trend name
- Empty AI input
- Unsupported AI values
- Missing AI model file
- CORS requests from deployed frontend
- Port 5000 already occupied

## Offline Behavior

If MongoDB is unavailable, the backend starts in offline mode. AI recommendations continue to work, while trend database operations may report database connectivity problems.
