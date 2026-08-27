import cv2
import mediapipe as mp


# Path of MediaPipe hand model
model_path = "models/hand_landmarker.task"


# Cache the detector so we only rebuild it when the confidence setting actually changes
# (rebuilding on every single frame would reload the model file each time, which is slow).
_cached_detector = None
_cached_confidence = None


def _get_detector(confidence):
    global _cached_detector, _cached_confidence

    if _cached_detector is None or _cached_confidence != confidence:
        base_options = mp.tasks.BaseOptions(
            model_asset_path=model_path
        )

        options = mp.tasks.vision.HandLandmarkerOptions(
            base_options=base_options,
            num_hands=2,
            min_hand_detection_confidence=confidence
        )

        _cached_detector = mp.tasks.vision.HandLandmarker.create_from_options(options)
        _cached_confidence = confidence

    return _cached_detector


def detect_hands(frame, confidence=0.5):

    # Convert BGR image to RGB
    rgb = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2RGB
    )

    # Convert to MediaPipe Image
    mp_image = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=rgb
    )

    # Detect hands
    detector = _get_detector(confidence)
    result = detector.detect(mp_image)

    # Return number of hands and full result
    return len(result.hand_landmarks), result