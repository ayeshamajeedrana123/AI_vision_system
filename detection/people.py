from ultralytics import YOLO

model = YOLO("yolo11l.pt")

def detect_people(image):

    results = model(image)

    people_count = 0

    for result in results:
        for box in result.boxes:

            class_id = int(box.cls[0])

            if class_id == 0:
                people_count += 1

    return people_count