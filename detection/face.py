import cv2
import mediapipe as mp


BaseOptions = mp.tasks.BaseOptions
FaceDetector = mp.tasks.vision.FaceDetector
FaceDetectorOptions = mp.tasks.vision.FaceDetectorOptions
VisionRunningMode = mp.tasks.vision.RunningMode


# Cache the detector so we only rebuild it when the confidence setting actually changes
# (rebuilding on every single frame would reload the model file each time, which is slow).
_cached_detector = None
_cached_confidence = None


def _get_detector(confidence):
    global _cached_detector, _cached_confidence

    if _cached_detector is None or _cached_confidence != confidence:
        options = FaceDetectorOptions(
            base_options=BaseOptions(
                model_asset_path="models/blaze_face_short_range.tflite"
            ),
            running_mode=VisionRunningMode.IMAGE,
            min_detection_confidence=confidence
        )
        _cached_detector = FaceDetector.create_from_options(options)
        _cached_confidence = confidence

    return _cached_detector


def detect_faces(frame, confidence=0.5):

    rgb = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2RGB
    )

    mp_image = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=rgb
    )

    detector = _get_detector(confidence)
    result = detector.detect(mp_image)

    if result.detections:
        return len(result.detections)

    return 0