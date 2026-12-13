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
import numpy as np
import pickle
import struct
from pathlib import Path
from typing import Iterable, Sequence

try:
    from PIL import Image
except ImportError as exc:
    raise SystemExit("Missing dependency: install Pillow (pip install pillow)") from exc

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import SGDClassifier
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import LinearSVC
except ImportError as exc:
    raise SystemExit("Missing dependency: install scikit-learn (pip install scikit-learn)") from exc

try:
    import kagglehub
except ImportError:
    kagglehub = None


DEFAULT_MODEL = Path(__file__).with_name("fashion_model.pkl")
DEFAULT_IMAGE_MODEL = Path(__file__).with_name("fashion_image_model.pkl")

IMAGE_SIZE = (64, 64)
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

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


OCCASIONS = ("college", "party", "wedding", "interview", "festival")
STYLES = ("casual", "western", "traditional", "formal", "trendy")

TRENDS_2026 = (
    "soft minimal silhouettes",
    "wide-leg tailoring",
    "bold monochrome",
    "textured fusion",
    "statement accessories",
    "sustainable fabrics",
)

OUTFIT_CATALOG = {
    ("college", "casual"): ("Casual College Chic", "Comfortable jeans, a pastel top, sneakers, and a tote bag.", ("soft minimal silhouettes", "sustainable fabrics")),
    ("college", "western"): ("Western Campus Look", "Trendy denim, a structured top, and stylish accessories.", ("wide-leg tailoring", "statement accessories")),
    ("college", "traditional"): ("Elegant College Ethnic", "A comfortable kurti with leggings and simple earrings.", ("textured fusion", "soft minimal silhouettes")),
    ("college", "formal"): ("Smart Campus Formal", "A crisp shirt with tailored trousers and loafers.", ("wide-leg tailoring", "bold monochrome")),
    ("college", "trendy"): ("Trendy Campus Outfit", "A modern co-ord set with clean sneakers.", ("bold monochrome", "statement accessories")),
    ("party", "casual"): ("Casual Party Look", "A stylish top with relaxed jeans and fashionable heels.", ("soft minimal silhouettes", "statement accessories")),
    ("party", "western"): ("Glam Western Look", "A chic dress with elegant jewelry and metallic accents.", ("bold monochrome", "statement accessories")),
    ("party", "traditional"): ("Party Ethnic Glam", "A festive ethnic outfit with statement jewelry.", ("textured fusion", "statement accessories")),
    ("party", "formal"): ("Elegant Evening", "A sleek evening outfit with a structured silhouette.", ("bold monochrome", "wide-leg tailoring")),
    ("party", "trendy"): ("Trending Party Style", "A modern sequined or bold-color outfit with a sculptural bag.", ("textured fusion", "statement accessories")),
    ("wedding", "casual"): ("Wedding Guest Comfort", "A lightweight elegant dress or kurta with delicate accessories.", ("soft minimal silhouettes", "sustainable fabrics")),
    ("wedding", "western"): ("Western Wedding Guest", "An elegant evening dress in a refined seasonal color.", ("bold monochrome", "soft minimal silhouettes")),
    ("wedding", "traditional"): ("Traditional Wedding Elegance", "An embellished saree or lehenga in rich wedding colors.", ("textured fusion", "statement accessories")),
    ("wedding", "formal"): ("Wedding Formal Chic", "A structured formal outfit in a rich festive shade.", ("wide-leg tailoring", "bold monochrome")),
    ("wedding", "trendy"): ("Modern Wedding Glam", "A contemporary festive silhouette with statement jewelry.", ("textured fusion", "statement accessories")),
    ("interview", "casual"): ("Neat Interview Look", "A modest blouse with clean tailored trousers.", ("soft minimal silhouettes", "wide-leg tailoring")),
    ("interview", "western"): ("Professional Western", "A fitted blazer, formal trousers, and closed-toe shoes.", ("wide-leg tailoring", "bold monochrome")),
    ("interview", "traditional"): ("Professional Ethnic", "A neatly styled kurta with formal trousers.", ("textured fusion", "soft minimal silhouettes")),
    ("interview", "formal"): ("Classic Interview Formal", "A tailored blazer, formal shirt, straight trousers, and polished shoes.", ("wide-leg tailoring", "bold monochrome")),
    ("interview", "trendy"): ("Modern Professional", "A contemporary smart-casual blazer and tailored trousers.", ("soft minimal silhouettes", "wide-leg tailoring")),
    ("festival", "casual"): ("Festive Casual", "A vibrant kurti with comfortable trousers and light jewelry.", ("textured fusion", "sustainable fabrics")),
    ("festival", "western"): ("Fusion Festival Look", "A modern fusion outfit with colorful accents.", ("textured fusion", "statement accessories")),
    ("festival", "traditional"): ("Traditional Festive Glam", "A colorful saree or embroidered ethnic ensemble.", ("textured fusion", "statement accessories")),
    ("festival", "formal"): ("Elegant Festival Style", "An elegant outfit in rich colors with subtle accessories.", ("bold monochrome", "wide-leg tailoring")),
    ("festival", "trendy"): ("Trendy Festive Fusion", "A fashionable fusion ensemble with statement jewelry.", ("textured fusion", "statement accessories")),
}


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
        texts, labels = dropdown_training_data()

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


def dropdown_training_data() -> tuple[list[str], list[str]]:
    """Generate training examples for every frontend occasion/style combination."""
    texts: list[str] = []
    labels: list[str] = []

    for (occasion, style), (name, description, trends) in OUTFIT_CATALOG.items():
        base = f"{occasion} occasion {style} style {name} {description}"
        variants = (
            base,
            f"recommend a {style} outfit for {occasion} {description}",
            f"2026 {occasion} fashion {style} style with {' '.join(trends)}",
            f"{name} for {occasion} using a trendy 2026 {style} look",
        )
        texts.extend(variants)
        labels.extend([f"{occasion}-{style}"] * len(variants))

    return texts, labels


def predict_outfit(
    occasion: str,
    style: str,
    model_path: str | Path = DEFAULT_MODEL,
) -> dict[str, object]:
    """Predict and explain the best dropdown combination and 2026 trend match."""
    occasion = occasion.strip().lower()
    style = style.strip().lower()

    if occasion not in OCCASIONS:
        raise ValueError(f"Occasion must be one of: {', '.join(OCCASIONS)}")
    if style not in STYLES:
        raise ValueError(f"Style must be one of: {', '.join(STYLES)}")

    model = load_model(model_path)
    query = f"{occasion} occasion {style} style fashion outfit 2026 trend"
    predicted_id = str(model.predict([query])[0])

    # The dropdown values are a closed set, so exact model/catalog validation
    # keeps recommendations deterministic and connected to the frontend.
    predicted_occasion, predicted_style = predicted_id.split("-", 1)
    key = (predicted_occasion, predicted_style)
    if key not in OUTFIT_CATALOG:
        key = (occasion, style)

    name, description, matching_trends = OUTFIT_CATALOG[key]
    return {
        "occasion": occasion,
        "style": style,
        "predicted_outfit_id": f"{key[0]}-{key[1]}",
        "name": name,
        "description": description,
        "matched_2026_trends": list(matching_trends),
        "2026_trend_context": "2026 style comparison: " + ", ".join(matching_trends),
    }


def build_image_model() -> Pipeline:
    """Create a new local image-classification model."""
    return Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", SGDClassifier(loss="hinge", max_iter=50, tol=1e-3, random_state=42)),
    ])


def read_image_file(path: str | Path) -> np.ndarray:
    """Read and preprocess an image file for prediction."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Image file not found: {path}")

    # Load and resize the image
    image = Image.open(path).convert("RGB")
    image = image.resize(IMAGE_SIZE, Image.ANTIALIAS)

    # Convert the image to a numpy array and normalize pixel values
    image_array = np.array(image) / 255.0
    return image_array


def extract_image_features(image_path: str | Path) -> np.ndarray:
    """Convert an outfit image into compact color and shape features."""
    with Image.open(image_path) as image:
        image = image.convert("RGB")
        image.thumbnail((IMAGE_SIZE[0] * 2, IMAGE_SIZE[1] * 2), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (IMAGE_SIZE[0] * 2, IMAGE_SIZE[1] * 2), "white")
        canvas.paste(image, ((canvas.width - image.width) // 2, (canvas.height - image.height) // 2))
        resized = np.asarray(canvas.resize(IMAGE_SIZE), dtype=np.float32) / 255.0

    # Normalized RGB pixels preserve visual appearance and garment silhouette.
    pixels = resized.reshape(-1)

    # Add color-distribution histograms so similar outfits cluster together.
    red = np.histogram(resized[:, :, 0], bins=16, range=(0, 1))[0]
    green = np.histogram(resized[:, :, 1], bins=16, range=(0, 1))[0]
    blue = np.histogram(resized[:, :, 2], bins=16, range=(0, 1))[0]

    gray = np.mean(resized, axis=2)
    horizontal = np.histogram(gray.mean(axis=0), bins=16, range=(0, 1))[0]
    vertical = np.histogram(gray.mean(axis=1), bins=16, range=(0, 1))[0]

    features = np.concatenate((pixels, red, green, blue, horizontal, vertical))
    return features / (np.linalg.norm(features) + 1e-12)


def load_image_dataset(dataset_path: str | Path) -> tuple[list[np.ndarray], list[str], list[str]]:
    """Load Kaggle-style folder datasets or a CSV (image_path,label)."""
    dataset_path = Path(dataset_path)
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset not found: {dataset_path}")

    entries: list[tuple[Path, str]] = []

    csv_files = list(dataset_path.rglob("*.csv"))
    for csv_file in csv_files:
        with csv_file.open("r", encoding="utf-8", newline="") as source:
            reader = csv.DictReader(source)
            fields = reader.fieldnames or []
            if not {"image_path", "label"}.issubset(fields):
                continue
            for row in reader:
                image_path = Path(row["image_path"])
                if not image_path.is_absolute():
                    image_path = csv_file.parent / image_path
                if image_path.exists():
                    entries.append((image_path, row["label"].strip().lower()))

    if not entries:
        for image_path in dataset_path.rglob("*"):
            if image_path.is_file() and image_path.suffix.lower() in IMAGE_EXTENSIONS:
                relative = image_path.relative_to(dataset_path)
                parts = [part.lower().strip().replace(" ", "-") for part in relative.parts[:-1]]

                # Accept either class folders (casual, formal...) or occasion-style folders.
                label = None
                for part in parts:
                    if part in STYLES or part in OCCASIONS:
                        label = part
                        break
                    if "-" in part:
                        occasion, style = part.split("-", 1)
                        if occasion in OCCASIONS and style in STYLES:
                            label = part
                            break

                if label is None:
                    label = relative.parts[-2].strip().lower()
                entries.append((image_path, label))

    if len(entries) < 2:
        raise ValueError("Dataset needs at least two images in class folders or a CSV")

    features: list[np.ndarray] = []
    labels: list[str] = []
    image_paths: list[str] = []
    for image_path, label in entries:
        try:
            features.append(extract_image_features(image_path))
            labels.append(label)
            image_paths.append(str(image_path))
        except Exception:
            continue

    if len(set(labels)) < 2:
        raise ValueError("Image dataset needs at least two different labels")
    return features, labels, image_paths


def train_image_model(
    dataset_path: str | Path,
    model_path: str | Path = DEFAULT_IMAGE_MODEL,
) -> tuple[Pipeline, float]:
    """Train a local visual outfit classifier from a Kaggle-style dataset."""
    dataset_path = Path(dataset_path)
    image_files = list(dataset_path.rglob("train-images-idx3-ubyte"))
    label_files = list(dataset_path.rglob("train-labels-idx1-ubyte"))

    if image_files and label_files:
        images = read_idx_images(image_files[0])
        all_labels = read_idx_labels(label_files[0])

        # Use 300 examples per garment type for practical local CPU training.
        selected_images: list[np.ndarray] = []
        labels: list[str] = []
        counts: dict[int, int] = {}
        for pixels, numeric_label in zip(images, all_labels):
            numeric_label = int(numeric_label)
            count = counts.get(numeric_label, 0)
            if count >= 300:
                continue
            selected_images.append(pixels)
            labels.append(FASHION_MNIST_CLASSES[numeric_label])
            counts[numeric_label] = count + 1

        features = extract_idx_features(np.asarray(selected_images, dtype=np.uint8))
    else:
        features, labels, _ = load_image_dataset(dataset_path)

    counts: dict[str, int] = {}
    for label in labels:
        counts[label] = counts.get(label, 0) + 1
    if min(counts.values()) < 2:
        raise ValueError("Each image label needs at least two examples for a held-out test")

    train_features, test_features, train_labels, test_labels = train_test_split(
        features,
        labels,
        test_size=0.2,
        random_state=42,
        stratify=labels,
    )

    model = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", SGDClassifier(loss="hinge", max_iter=50, tol=1e-3, random_state=42)),
    ])
    model.fit(train_features, train_labels)

    predictions = model.predict(test_features)
    accuracy = sum(pred == actual for pred, actual in zip(predictions, test_labels)) / len(test_labels)

    model_path = Path(model_path)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    with model_path.open("wb") as destination:
        pickle.dump(model, destination)

    return model, accuracy


def predict_image(
    image_path: str | Path,
    model_path: str | Path = DEFAULT_IMAGE_MODEL,
) -> dict[str, object]:
    """Analyze an image and return the predicted outfit plus 2026 trend guidance."""
    image_path = Path(image_path)
    if not image_path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    model_path = Path(model_path)
    if not model_path.exists():
        raise FileNotFoundError(f"Image model not found: {model_path}. Run 'train-images' first.")

    with model_path.open("rb") as source:
        model = pickle.load(source)

    try:
        if getattr(model, "n_features_in_", 0) == 832:
            with Image.open(image_path) as image:
                pixels = np.asarray(image.convert("L").resize((28, 28)), dtype=np.float32) / 255.0
            flat = pixels.reshape(-1)
            histogram = np.histogram(pixels, bins=16, range=(0, 1))[0]
            horizontal = np.histogram(pixels.mean(axis=0), bins=16, range=(0, 1))[0]
            vertical = np.histogram(pixels.mean(axis=1), bins=16, range=(0, 1))[0]
            feature = np.concatenate((flat, histogram, horizontal, vertical))
            features = (feature / (np.linalg.norm(feature) + 1e-12)).reshape(1, -1)
            predicted_label = str(model.predict(features)[0])
        else:
            features = extract_image_features(image_path).reshape(1, -1)
            predicted_label = str(model.predict(features)[0])
    except ValueError:
        with Image.open(image_path) as image:
            pixels = np.asarray(image.convert("L").resize((28, 28)), dtype=np.float32) / 255.0
        flat = pixels.reshape(-1)
        histogram = np.histogram(pixels, bins=16, range=(0, 1))[0]
        horizontal = np.histogram(pixels.mean(axis=0), bins=16, range=(0, 1))[0]
        vertical = np.histogram(pixels.mean(axis=1), bins=16, range=(0, 1))[0]
        feature = np.concatenate((flat, histogram, horizontal, vertical))
        features = (feature / (np.linalg.norm(feature) + 1e-12)).reshape(1, -1)
        predicted_label = str(model.predict(features)[0])

    if predicted_label in (OCCASIONS + STYLES):
        if predicted_label in OCCASIONS:
            occasion = predicted_label
            style = "trendy"
        else:
            style = predicted_label
            occasion = "party"
    elif "-" in predicted_label:
        occasion, style = predicted_label.split("-", 1)
    else:
        fashion_mapping = {
            "t-shirt": ("college", "casual"),
            "trouser": ("college", "formal"),
            "pullover": ("interview", "casual"),
            "dress": ("party", "western"),
            "coat": ("interview", "formal"),
            "sandal": ("festival", "casual"),
            "shirt": ("college", "formal"),
            "sneaker": ("college", "trendy"),
            "bag": ("party", "trendy"),
            "ankle boot": ("party", "western"),
        }
        occasion, style = fashion_mapping.get(predicted_label, ("party", "trendy"))

    occasion = occasion if occasion in OCCASIONS else "party"
    style = style if style in STYLES else "trendy"
    name, description, trends = OUTFIT_CATALOG[(occasion, style)]

    return {
        "image": str(image_path.resolve()),
        "predicted_label": predicted_label,
        "occasion": occasion,
        "style": style,
        "name": name,
        "description": description,
        "current_2026_trends": list(trends),
    }


def download_fashion_mnist() -> Path:
    """Download Fashion-MNIST with kagglehub and return the local dataset path."""
    if kagglehub is None:
        raise SystemExit("Missing dependency: install kagglehub in the project environment")

    path = Path(kagglehub.dataset_download("zalando-research/fashionmnist"))
    if not path.exists():
        raise FileNotFoundError(f"Kaggle dataset was not downloaded: {path}")
    return path


FASHION_MNIST_CLASSES = (
    "t-shirt", "trouser", "pullover", "dress", "coat",
    "sandal", "shirt", "sneaker", "bag", "ankle boot",
)


def read_idx_images(path: Path) -> np.ndarray:
    with path.open("rb") as source:
        magic, count, rows, columns = struct.unpack(">IIII", source.read(16))
        if magic != 2051:
            raise ValueError(f"Invalid IDX image file: {path}")
        return np.frombuffer(source.read(), dtype=np.uint8).reshape(count, rows, columns)


def read_idx_labels(path: Path) -> np.ndarray:
    with path.open("rb") as source:
        magic, count = struct.unpack(">II", source.read(8))
        if magic != 2049:
            raise ValueError(f"Invalid IDX label file: {path}")
        return np.frombuffer(source.read(), dtype=np.uint8)


def extract_idx_features(images: np.ndarray) -> list[np.ndarray]:
    features: list[np.ndarray] = []
    for pixels in images:
        resized = np.asarray(pixels, dtype=np.float32) / 255.0
        flat = resized.reshape(-1)
        red = np.histogram(resized, bins=16, range=(0, 1))[0]
        horizontal = np.histogram(resized.mean(axis=0), bins=16, range=(0, 1))[0]
        vertical = np.histogram(resized.mean(axis=1), bins=16, range=(0, 1))[0]
        feature = np.concatenate((flat, red, horizontal, vertical))
        features.append(feature / (np.linalg.norm(feature) + 1e-12))
    return features


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Train and use the Fashion-AI local model")
    subcommands = parser.add_subparsers(dest="command", required=True)

    train_parser = subcommands.add_parser("train", help="Train the model")
    train_parser.add_argument("--data", help="Optional CSV or JSON training file")
    train_parser.add_argument("--model", default=str(DEFAULT_MODEL), help="Model output path")

    predict_parser = subcommands.add_parser("predict", help="Predict an outfit category")
    predict_parser.add_argument("text", nargs="+", help="Text to classify")
    predict_parser.add_argument("--model", default=str(DEFAULT_MODEL), help="Saved model path")

    recommend_parser = subcommands.add_parser("recommend", help="Recommend an outfit from dropdown choices")
    recommend_parser.add_argument("occasion", choices=OCCASIONS)
    recommend_parser.add_argument("style", choices=STYLES)
    recommend_parser.add_argument("--model", default=str(DEFAULT_MODEL), help="Saved model path")

    download_parser = subcommands.add_parser("download-kaggle", help="Download Fashion-MNIST from Kaggle")

    train_images_parser = subcommands.add_parser("train-images", help="Train from a Kaggle-style image folder")
    train_images_parser.add_argument("dataset", help="Dataset directory containing class folders")
    train_images_parser.add_argument("--model", default=str(DEFAULT_IMAGE_MODEL), help="Saved image model path")

    analyze_parser = subcommands.add_parser("analyze-image", help="Analyze an outfit image")
    analyze_parser.add_argument("image", help="Outfit image path")
    analyze_parser.add_argument("--model", default=str(DEFAULT_IMAGE_MODEL), help="Saved image model path")

    args = parser.parse_args(argv)

    if args.command == "train":
        model, accuracy = train_model(args.data, args.model)
        print(f"Training complete: {accuracy * 100:.2f}% accuracy")
        print(f"Saved model: {Path(args.model).resolve()}")
        print(f"Classes: {', '.join(sorted(model.classes_))}")
    elif args.command == "recommend":
        print(json.dumps(predict_outfit(args.occasion, args.style, args.model), indent=2))
    elif args.command == "train-images":
        model, accuracy = train_image_model(args.dataset, args.model)
        print(f"Image training complete: {accuracy * 100:.2f}% accuracy")
        print(f"Saved image model: {Path(args.model).resolve()}")
    elif args.command == "analyze-image":
        result = predict_image(args.image, args.model)
        print(json.dumps(result, indent=2))
    elif args.command == "download-kaggle":
        path = download_fashion_mnist()
        print(f"Path to dataset files: {path}")
    else:
        text = " ".join(args.text)
        print(predict(text, args.model))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
    raise SystemExit(main())
