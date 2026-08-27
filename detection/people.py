from ultralytics import YOLO

model = YOLO("yolo11l.pt")

# COCO class IDs for objects people commonly carry/use.
# The YOLO model already detects all 80 COCO classes in one pass —
# we're just choosing to read out this subset instead of discarding it.
PEOPLE_RELATED_OBJECTS = {
    24: "backpack",
    26: "handbag",
    28: "suitcase",
    39: "bottle",
    41: "cup",
    56: "chair",
    63: "laptop",
    67: "cell phone",
    73: "book",
}


def detect_people(image, people_confidence=0.5, object_confidence=0.5):
    """
    Returns (people_count, object_counts_dict)
    object_counts_dict looks like: {"backpack": 2, "cell phone": 1}

    people_confidence and object_confidence are applied independently:
    we run YOLO once with a low blanket threshold to catch everything,
    then keep only the detections that clear the correct threshold for
    their category (person vs object).
    """

    # Run with the lowest of the two thresholds so nothing relevant gets
    # discarded by YOLO itself before we get a chance to filter it ourselves.
    blanket_confidence = min(people_confidence, object_confidence)

    results = model(image, conf=blanket_confidence)

    people_count = 0
    object_counts = {}

    for result in results:
        for box in result.boxes:

            class_id = int(box.cls[0])
            box_confidence = float(box.conf[0])

            if class_id == 0:
                if box_confidence >= people_confidence:
                    people_count += 1
            elif class_id in PEOPLE_RELATED_OBJECTS:
                if box_confidence >= object_confidence:
                    label = PEOPLE_RELATED_OBJECTS[class_id]
                    object_counts[label] = object_counts.get(label, 0) + 1

    return people_count, object_counts