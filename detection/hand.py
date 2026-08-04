import cv2
import mediapipe as mp


# Path of MediaPipe hand model
model_path = "models/hand_landmarker.task"


# Create MediaPipe options
base_options = mp.tasks.BaseOptions(
    model_asset_path=model_path
)


options = mp.tasks.vision.HandLandmarkerOptions(
    base_options=base_options,
    num_hands=2
)


# Create detector
hand_detector = mp.tasks.vision.HandLandmarker.create_from_options(
    options
)



def detect_hands(frame):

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
    result = hand_detector.detect(mp_image)


    # Return number of hands and full result
    return len(result.hand_landmarks), result