# AI Module

## Purpose

The AI module trains and runs local machine-learning models for Fashion-AI outfit recommendations.

## Components

- `model.py`: training, prediction, recommendation, and image-analysis logic
- `fashion_model.pkl`: trained text outfit recommendation model
- Optional `fashion_image_model.pkl`: trained image classification model

## Use Case

Given an occasion and fashion style, the module predicts an outfit combination and returns a description and 2026 fashion trend context.

## Input

```json
{
  "occasion": "party",
  "style": "western"
}
```

## Output

```json
{
  "name": "Glam Western Look",
  "description": "A chic dress with elegant jewelry and metallic accents.",
  "occasion": "party",
  "style": "western",
  "matched_2026_trends": [
    "bold monochrome",
    "statement accessories"
  ]
}
```

## Model Details

- Text feature extraction: TF-IDF
- Text classifier: LinearSVC
- N-gram range: 1–2
- Maximum features: 20,000
- Training classes: 25 occasion-style combinations
- Starter training accuracy: 100%
- Model file: `fashion_model.pkl`

The optional image model uses an SGD classifier, hinge loss, 64×64 images, RGB histograms, and shape features.

## Commands

```bash
python ai_module/model.py train
python ai_module/model.py recommend party western
python ai_module/model.py predict "wedding dress with elegant jewelry"
python ai_module/model.py analyze-image path/to/image.jpg --model ai_module/fashion_image_model.pkl
```

## Test Cases

| ID     | Input                     | Expected Output                        |
|--------|---------------------------|---------------------------------------|
| AI-01  | `party`, `western`        | Glam Western Look recommendation       |
| AI-02  | `college`, `casual`       | Casual College Chic or valid catalog fallback |
| AI-03  | `wedding`, `traditional`  | Traditional Wedding Elegance          |
| AI-04  | `interview`, `formal`     | Classic Interview Formal               |
| AI-05  | Empty text                | Validation error                      |
| AI-06  | Missing model file         | Clear missing-model error             |
| AI-07  | Invalid occasion           | Supported occasion validation error    |
| AI-08  | Invalid style             | Supported style validation error       |

## Edge Cases

- Missing or corrupted model file
- Empty prediction text
- Unsupported occasion or style
- Unknown text input
- Image file missing or unreadable
- Image dataset containing fewer than two classes
- Image dataset without at least two examples per class
- Model or image dimensions mismatch

## Dependencies

```text
numpy
scikit-learn
Pillow
kagglehub (optional)
```
