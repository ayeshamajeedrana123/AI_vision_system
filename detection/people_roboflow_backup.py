import os

from dotenv import load_dotenv
from inference_sdk import InferenceHTTPClient


# Load .env file
load_dotenv()


# Get Roboflow API key from .env
ROBOFLOW_API_KEY = os.getenv("ROBOFLOW_API_KEY")


# Check API key
if not ROBOFLOW_API_KEY:
    raise ValueError("ROBOFLOW_API_KEY not found in .env")


# Create Roboflow client
CLIENT = InferenceHTTPClient(
    api_url="https://serverless.roboflow.com",
    api_key=ROBOFLOW_API_KEY
)


MODEL_ID = "people-detection-4kyfn/4"

# Minimum confidence a detection needs to count as a real person
CONFIDENCE_THRESHOLD = 0.5

# If two boxes overlap more than this, treat them as the same person
IOU_THRESHOLD = 0.4


def _box_to_corners(p):
    # Roboflow gives center x/y + width/height — convert to corner coordinates
    x1 = p["x"] - p["width"] / 2
    y1 = p["y"] - p["height"] / 2
    x2 = p["x"] + p["width"] / 2
    y2 = p["y"] + p["height"] / 2
    return x1, y1, x2, y2


def _iou(p1, p2):
    x1a, y1a, x2a, y2a = _box_to_corners(p1)
    x1b, y1b, x2b, y2b = _box_to_corners(p2)

    inter_x1 = max(x1a, x1b)
    inter_y1 = max(y1a, y1b)
    inter_x2 = min(x2a, x2b)
    inter_y2 = min(y2a, y2b)

    inter_area = max(0, inter_x2 - inter_x1) * max(0, inter_y2 - inter_y1)

    area_a = (x2a - x1a) * (y2a - y1a)
    area_b = (x2b - x1b) * (y2b - y1b)

    union_area = area_a + area_b - inter_area

    if union_area == 0:
        return 0

    return inter_area / union_area


def _remove_duplicates(predictions):
    # Sort by confidence, keep the strongest box, drop overlapping weaker ones
    sorted_preds = sorted(
        predictions,
        key=lambda p: p.get("confidence", 0),
        reverse=True
    )

    kept = []

    for pred in sorted_preds:
        is_duplicate = False

        for kept_pred in kept:
            if _iou(pred, kept_pred) > IOU_THRESHOLD:
                is_duplicate = True
                break

        if not is_duplicate:
            kept.append(pred)

    return kept


def detect_people(image):

    result = CLIENT.infer(
        image,
        model_id=MODEL_ID
    )

    predictions = result.get("predictions", [])

    # Step 1: drop low-confidence guesses
    filtered_predictions = [
        p for p in predictions
        if p.get("confidence", 0) >= CONFIDENCE_THRESHOLD
    ]

    # Step 2: drop overlapping duplicate boxes for the same person
    final_predictions = _remove_duplicates(filtered_predictions)

    people_count = len(final_predictions)

    return people_count