"""Local trainable AI model for Fashion-AI.

This module deliberately lives alone and has no dependencies on any of the
team-member UI modules.  It trains a text classifier and saves it to disk.

Example:
    python ai_module/model.py train
    python ai_module/model.py predict "wedding dress with elegant jewelry"
"""

from __future__ import annotations

import argparse
import csv
import json
import pickle
from pathlib import Path
from typing import Iterable, Sequence

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.pipeline import Pipeline
    from sklearn.svm import LinearSVC
except ImportError as exc:
    raise SystemExit("Missing dependency: install scikit-learn (pip install scikit-learn)") from exc


DEFAULT_MODEL = Path(__file__).with_name("fashion_model.pkl")

# Small starter dataset.  Teams can add rows to a CSV/JSON file and retrain.
TRAINING_DATA = (
    ("comfortable casual clothes for college and everyday wear", "casual"),
    ("simple jeans tshirt sneakers and relaxed daily outfit", "casual"),
    ("streetwear hoodie cargo pants and chunky shoes", "casual"),
    ("minimal neutral wardrobe for coffee and shopping", "casual"),
    ("weekend denim jacket top and comfortable sandals", "casual"),
    ("confident black outfit for a party with bold makeup", "party"),
    ("glamorous evening dress heels and sparkling accessories", "party"),
    ("club look with sequins leather jacket and boots", "party"),
    ("night party outfit with stylish shiny top", "party"),
    ("cocktail party gown and elegant handbag", "party"),
    ("traditional saree kurta and festive jewelry", "festival"),
    ("colorful ethnic dress for diwali or a cultural celebration", "festival"),
    ("festival outfit with lehenga dupatta and bangles", "festival"),
    ("traditional Indian clothes for navratri and family function", "festival"),
    ("embroidered kurti scarf and festive footwear", "festival"),
    ("professional interview suit blazer formal shirt and shoes", "formal"),
    ("office wear trousers button shirt and conservative blazer", "formal"),
    ("business meeting formal dress and polished shoes", "formal"),
    ("wedding guest formal outfit elegant suit", "formal"),
    ("graduation ceremony smart formal clothes", "formal"),
    ("luxury celebrity inspired red carpet outfit", "trending"),
    ("currently trending oversized blazer and wide leg pants", "trending"),
    ("viral fashion style popular celebrity street style", "trending"),
    ("latest runway inspired modern outfit", "trending"),
    ("popular monochrome aesthetic and fashion trend", "trending"),
)


def build_model() -> Pipeline:
    """Create a new local text-classification model."""
    return Pipeline([
        ("tfidf", TfidfVectorizer(
            lowercase=True,
            ngram_range=(1, 2),
            sublinear_tf=True,
            max_features=20_000,
        )),
        ("classifier", LinearSVC()),
    ])


def read_training_file(path: str | Path) -> tuple[list[str], list[str]]:
    """Read CSV (text,label) or JSON ([{'text': ..., 'label': ...}] )."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Training file not found: {path}")

    texts: list[str] = []
    labels: list[str] = []

    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError("JSON training data must be a list of objects")
        for row in data:
            texts.append(str(row["text"]).strip())
            labels.append(str(row["label"]).strip().lower())
    elif path.suffix.lower() == ".csv":
        with path.open("r", encoding="utf-8", newline="") as source:
            reader = csv.DictReader(source)
            if not {"text", "label"}.issubset(reader.fieldnames or []):
                raise ValueError("CSV must contain 'text' and 'label' columns")
            for row in reader:
                texts.append(row["text"].strip())
                labels.append(row["label"].strip().lower())
    else:
        raise ValueError("Training file must be .csv or .json")

    if not texts:
        raise ValueError("Training file contains no examples")
    return texts, labels


def train_model(
    training_file: str | Path | None = None,
    model_path: str | Path = DEFAULT_MODEL,
) -> tuple[Pipeline, float]:
    """Train the model and save it.

    Accuracy reported here is training accuracy.  It can reach 100% on these
    examples, but 100% training accuracy does not guarantee perfect results on
    unseen user text.
    """
    if training_file:
        texts, labels = read_training_file(training_file)
    else:
        texts = [item[0] for item in TRAINING_DATA]
        labels = [item[1] for item in TRAINING_DATA]

    if len(set(labels)) < 2:
        raise ValueError("Provide at least two labels")
    if any(not text for text in texts):
        raise ValueError("Every training example must contain text")

    model = build_model()
    model.fit(texts, labels)

    predictions = model.predict(texts)
    accuracy = sum(pred == actual for pred, actual in zip(predictions, labels)) / len(labels)

    model_path = Path(model_path)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    with model_path.open("wb") as destination:
        pickle.dump(model, destination)

    return model, accuracy


def load_model(model_path: str | Path = DEFAULT_MODEL) -> Pipeline:
    model_path = Path(model_path)
    if not model_path.exists():
        raise FileNotFoundError(
            f"Model not found: {model_path}. Run 'python model.py train' first."
        )
    with model_path.open("rb") as source:
        return pickle.load(source)


def predict(text: str | Iterable[str], model_path: str | Path = DEFAULT_MODEL) -> str | list[str]:
    """Predict one label or a list of labels from natural-language text."""
    model = load_model(model_path)
    if isinstance(text, str):
        cleaned = text.strip()
        if not cleaned:
            raise ValueError("Text cannot be empty")
        return str(model.predict([cleaned])[0])

    texts = [str(item).strip() for item in text]
    if not texts or any(not item for item in texts):
        raise ValueError("Every prediction text must be non-empty")
    return [str(item) for item in model.predict(texts)]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Train and use the Fashion-AI local model")
    subcommands = parser.add_subparsers(dest="command", required=True)

    train_parser = subcommands.add_parser("train", help="Train the model")
    train_parser.add_argument("--data", help="Optional CSV or JSON training file")
    train_parser.add_argument("--model", default=str(DEFAULT_MODEL), help="Model output path")

    predict_parser = subcommands.add_parser("predict", help="Predict an outfit category")
    predict_parser.add_argument("text", nargs="+", help="Text to classify")
    predict_parser.add_argument("--model", default=str(DEFAULT_MODEL), help="Saved model path")

    args = parser.parse_args(argv)

    if args.command == "train":
        model, accuracy = train_model(args.data, args.model)
        print(f"Training complete: {accuracy * 100:.2f}% accuracy")
        print(f"Saved model: {Path(args.model).resolve()}")
        print(f"Classes: {', '.join(sorted(model.classes_))}")
    else:
        text = " ".join(args.text)
        print(predict(text, args.model))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
    raise SystemExit(main())
