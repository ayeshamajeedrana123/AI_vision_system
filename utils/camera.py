import cv2

camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Camera not opened")


def get_frame():
    if not camera.isOpened():
        return None

    success, frame = camera.read()

    if not success:
        return None

    return frame


def release_camera():
    if camera.isOpened():
        camera.release()