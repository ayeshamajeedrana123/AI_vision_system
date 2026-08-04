import os
from fastapi import FastAPI, Request, File, UploadFile, Form
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse
from starlette.middleware.sessions import SessionMiddleware
from dotenv import load_dotenv

import numpy as np
import cv2

from detection.people import detect_people
from detection.face import detect_faces
from detection.hand import detect_hands
from detection.finger import count_fingers

from auth import verify_user, is_logged_in

load_dotenv()

app = FastAPI(
    title="AI Vision System API",
    description="Computer Vision API for people, face, hand and finger detection",
    version="1.0.0"
)

# Session support (needed for login)
app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("SECRET_KEY", "dev-secret")
)

# Serve CSS and JavaScript
app.mount(
    "/static",
    StaticFiles(directory="static"),
    name="static"
)

# Load HTML templates
templates = Jinja2Templates(
    directory="templates"
)

# ============================================================
# LOGIN / LOGOUT
# ============================================================
@app.get("/login")
def login_page(request: Request):
    if is_logged_in(request):
        return RedirectResponse(url="/", status_code=303)
    return templates.TemplateResponse(
        request=request,
        name="login.html"
    )


@app.post("/login")
def login(request: Request, username: str = Form(...), password: str = Form(...)):
    if verify_user(username, password):
        request.session["user"] = username
        return RedirectResponse(url="/", status_code=303)
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"error": "Invalid username or password"}
    )


@app.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login", status_code=303)


# ============================================================
# FRONTEND HOME PAGE (PROTECTED)
# ============================================================
@app.get("/")
def home(request: Request):
    if not is_logged_in(request):
        return RedirectResponse(url="/login", status_code=303)
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"user": request.session.get("user")}
    )


# ============================================================
# AI DETECTION API (PROTECTED)
# ============================================================
@app.post("/detect")
async def detect(request: Request, file: UploadFile = File(...)):

    if not is_logged_in(request):
        return {"error": "Not authenticated. Please log in."}

    # Read the image frame sent from the browser
    contents = await file.read()
    npimg = np.frombuffer(contents, np.uint8)
    frame = cv2.imdecode(npimg, cv2.IMREAD_COLOR)

    if frame is None:
        return {
            "error": "Camera frame not available"
        }

    # ========================================================
    # PEOPLE DETECTION
    # ========================================================
    try:
        people_count = detect_people(frame)
    except Exception as e:
        people_count = "Error"
        print("People Error:", e)

    # ========================================================
    # FACE DETECTION
    # ========================================================
    try:
        face_count = detect_faces(frame)
    except Exception as e:
        face_count = "Error"
        print("Face Error:", e)

    # ========================================================
    # HAND DETECTION
    # ========================================================
    try:
        hand_count, hand_result = detect_hands(frame)
    except Exception as e:
        hand_count = 0
        hand_result = None
        print("Hand Error:", e)

    # ========================================================
    # FINGER COUNTING
    # ========================================================
    finger_count = 0
    try:
        if hand_result and hand_result.hand_landmarks:
            for i in range(len(hand_result.hand_landmarks)):
                landmarks = hand_result.hand_landmarks[i]
                handedness = (
                    hand_result
                    .handedness[i][0]
                    .category_name
                )

                finger_count += count_fingers(
                    landmarks,
                    handedness
                )
    except Exception as e:
        print("Finger Error:", e)

    # ========================================================
    # RETURN RESULTS
    # ========================================================
    return {
        "people": people_count,
        "faces": face_count,
        "hands": hand_count,
        "fingers": finger_count
    }