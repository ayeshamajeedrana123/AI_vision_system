import os
from fastapi import FastAPI, Request, File, UploadFile, Form
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse
from starlette.middleware.sessions import SessionMiddleware
from dotenv import load_dotenv

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np
import cv2

from detection.people import detect_people
from detection.face import detect_faces
from detection.hand import detect_hands
from detection.finger import count_fingers

from auth import verify_user, is_logged_in, require_role
from database import log_action, log_detection, SessionLocal, AuditLog, User, DetectionLog, get_settings, update_settings
import bcrypt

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
# SHARED HELPERS
# ============================================================
def get_weekly_chart_data():
    """Detections per day for the last 7 days (Pakistan time).
    Shared by both the dashboard and analytics pages so the numbers always match."""
    db = SessionLocal()
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    recent_logs = db.query(DetectionLog).filter(
        DetectionLog.timestamp >= seven_days_ago
    ).all()
    db.close()

    day_counts = {}
    for log in recent_logs:
        pk_time = log.timestamp.replace(tzinfo=timezone.utc).astimezone(ZoneInfo("Asia/Karachi"))
        day_key = pk_time.strftime("%d %b")
        day_counts[day_key] = day_counts.get(day_key, 0) + 1

    return list(day_counts.keys()), list(day_counts.values())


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
    user = verify_user(username, password)
    if user:
        request.session["user"] = user.username
        request.session["role"] = user.role
        log_action(user.username, "login")
        return RedirectResponse(url="/", status_code=303)
    log_action(username, "login_failed", details="Invalid credentials")
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"error": "Invalid username or password"}
    )


@app.get("/logout")
def logout(request: Request):
    username = request.session.get("user")
    if username:
        log_action(username, "logout")
    request.session.clear()
    return RedirectResponse(url="/login", status_code=303)


# ============================================================
# FRONTEND HOME PAGE (PROTECTED) — now renders dashboard.html
# ============================================================
@app.get("/")
def home(request: Request):
    if not is_logged_in(request):
        return RedirectResponse(url="/login", status_code=303)

    settings = get_settings()
    chart_labels, chart_values = get_weekly_chart_data()

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "user": request.session.get("user"),
            "role": request.session.get("role"),
            "active_page": "dashboard",
            "camera_resolution": settings.camera_resolution,
            "chart_labels": chart_labels,
            "chart_values": chart_values
        }
    )


# ============================================================
# ANALYTICS PAGE (PROTECTED)
# ============================================================
@app.get("/analytics")
def analytics_page(request: Request):
    if not is_logged_in(request):
        return RedirectResponse(url="/login", status_code=303)

    from sqlalchemy import func

    db = SessionLocal()

    # ---- Summary totals ----
    total_runs = db.query(DetectionLog).count()
    total_people = db.query(func.sum(DetectionLog.people_count)).scalar() or 0
    total_faces = db.query(func.sum(DetectionLog.face_count)).scalar() or 0
    total_hands = db.query(func.sum(DetectionLog.hand_count)).scalar() or 0
    total_fingers = db.query(func.sum(DetectionLog.finger_count)).scalar() or 0
    total_objects = db.query(func.sum(DetectionLog.object_count)).scalar() or 0

    # ---- Last 7 days, detections per day (converted to Pakistan time) ----
    chart_labels, chart_values = get_weekly_chart_data()

    # ---- Recent 10 detection runs (converted to Pakistan time) ----
    recent_runs = db.query(DetectionLog).order_by(
        DetectionLog.timestamp.desc()
    ).limit(10).all()

    for run in recent_runs:
        pk_time = run.timestamp.replace(tzinfo=timezone.utc).astimezone(ZoneInfo("Asia/Karachi"))
        run.display_time = pk_time.strftime("%d %b, %I:%M %p")
        matching_user = db.query(User).filter(User.username == run.username).first()
        run.role = matching_user.role if matching_user else "unknown"

    db.close()

    return templates.TemplateResponse(
        request=request,
        name="analytics.html",
        context={
            "user": request.session.get("user"),
            "role": request.session.get("role"),
            "active_page": "analytics",
            "total_runs": total_runs,
            "total_people": total_people,
            "total_faces": total_faces,
            "total_hands": total_hands,
            "total_fingers": total_fingers,
            "total_objects": total_objects,
            "chart_labels": chart_labels,
            "chart_values": chart_values,
            "recent_runs": recent_runs
        }
    )


# ============================================================
# USERS PAGE (ADMIN ONLY)
# ============================================================
@app.get("/users")
def users_page(request: Request):
    if not is_logged_in(request):
        return RedirectResponse(url="/login", status_code=303)
    if not require_role(request, ["admin"]):
        return RedirectResponse(url="/", status_code=303)

    db = SessionLocal()
    all_users = db.query(User).order_by(User.created_at.asc()).all()
    db.close()

    return templates.TemplateResponse(
        request=request,
        name="users.html",
        context={
            "user": request.session.get("user"),
            "role": request.session.get("role"),
            "active_page": "users",
            "users": all_users
        }
    )


@app.post("/users/add")
def add_user(request: Request, username: str = Form(...), password: str = Form(...), role: str = Form(...)):
    if not is_logged_in(request) or not require_role(request, ["admin"]):
        return RedirectResponse(url="/", status_code=303)

    db = SessionLocal()
    existing = db.query(User).filter(User.username == username).first()
    if existing:
        db.close()
        db2 = SessionLocal()
        all_users = db2.query(User).order_by(User.created_at.asc()).all()
        db2.close()
        return templates.TemplateResponse(
            request=request,
            name="users.html",
            context={
                "user": request.session.get("user"),
                "role": request.session.get("role"),
                "active_page": "users",
                "users": all_users,
                "error": f"Username '{username}' already exists."
            }
        )

    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    new_user = User(username=username, password_hash=hashed, role=role)
    db.add(new_user)
    db.commit()
    db.close()

    log_action(request.session.get("user"), "create_user", details=f"created '{username}' with role '{role}'")

    return RedirectResponse(url="/users", status_code=303)


@app.post("/users/update-role")
def update_user_role(request: Request, user_id: int = Form(...), role: str = Form(...)):
    if not is_logged_in(request) or not require_role(request, ["admin"]):
        return RedirectResponse(url="/", status_code=303)

    db = SessionLocal()
    target = db.query(User).filter(User.id == user_id).first()
    if target and target.username != request.session.get("user"):
        old_role = target.role
        target.role = role
        db.commit()
        log_action(request.session.get("user"), "update_role", details=f"changed '{target.username}' from '{old_role}' to '{role}'")
    db.close()

    return RedirectResponse(url="/users", status_code=303)


@app.post("/users/delete")
def delete_user(request: Request, user_id: int = Form(...)):
    if not is_logged_in(request) or not require_role(request, ["admin"]):
        return RedirectResponse(url="/", status_code=303)

    db = SessionLocal()
    target = db.query(User).filter(User.id == user_id).first()
    if target and target.username != request.session.get("user"):
        deleted_name = target.username
        db.delete(target)
        db.commit()
        log_action(request.session.get("user"), "delete_user", details=f"deleted '{deleted_name}'")
    db.close()

    return RedirectResponse(url="/users", status_code=303)


# ============================================================
# SETTINGS PAGE (ADMIN ONLY)
# ============================================================
@app.get("/settings")
def settings_page(request: Request):
    if not is_logged_in(request):
        return RedirectResponse(url="/login", status_code=303)
    if not require_role(request, ["admin"]):
        return RedirectResponse(url="/", status_code=303)

    settings = get_settings()

    return templates.TemplateResponse(
        request=request,
        name="settings.html",
        context={
            "user": request.session.get("user"),
            "role": request.session.get("role"),
            "active_page": "settings",
            "settings": settings
        }
    )


@app.post("/settings/update")
def settings_update(
    request: Request,
    camera_resolution: str = Form(...),
    people_confidence: float = Form(...),
    object_confidence: float = Form(...),
    face_confidence: float = Form(...),
    hand_confidence: float = Form(...),
    finger_threshold: float = Form(...)
):
    if not is_logged_in(request) or not require_role(request, ["admin"]):
        return RedirectResponse(url="/", status_code=303)

    update_settings(
        camera_resolution=camera_resolution,
        people_confidence=people_confidence,
        object_confidence=object_confidence,
        face_confidence=face_confidence,
        hand_confidence=hand_confidence,
        finger_threshold=finger_threshold
    )

    log_action(
        request.session.get("user"),
        "update_settings",
        details=f"resolution={camera_resolution}, people={people_confidence}, face={face_confidence}, hand={hand_confidence}, finger={finger_threshold}"
    )

    settings = get_settings()

    return templates.TemplateResponse(
        request=request,
        name="settings.html",
        context={
            "user": request.session.get("user"),
            "role": request.session.get("role"),
            "active_page": "settings",
            "settings": settings,
            "message": "Settings saved successfully."
        }
    )


# ============================================================
# AUDIT LOGS PAGE (PROTECTED) — shows real data from database
# ============================================================
@app.get("/audit-logs")
def audit_logs_page(request: Request):

    if not is_logged_in(request):
        return RedirectResponse(url="/login", status_code=303)
    if not require_role(request, ["admin"]):
        return RedirectResponse(url="/", status_code=303)
    db = SessionLocal()
    logs = db.query(AuditLog).order_by(
        AuditLog.timestamp.desc()
    ).limit(100).all()

    for log in logs:
        if log.timestamp:
            utc_time = log.timestamp.replace(tzinfo=timezone.utc)

            pk_time = utc_time.astimezone(
                ZoneInfo("Asia/Karachi")
            )

            log.display_time = pk_time.strftime(
                "%d %b %Y, %I:%M %p"
            )

    db.close()

    return templates.TemplateResponse(
        request=request,
        name="audit_logs.html",
        context={
            "user": request.session.get("user"),
            "role": request.session.get("role"),
            "active_page": "audit_logs",
            "logs": logs
        }
    )

# ============================================================
# AI DETECTION API (PROTECTED)
# ============================================================
@app.post("/detect")
async def detect(request: Request, file: UploadFile = File(...)):

    if not is_logged_in(request):
        return {"error": "Not authenticated. Please log in."}
    if not require_role(request, ["admin", "operator"]):
        return {"error": "Viewers cannot run detection."}

    username = request.session.get("user")
    log_action(username, "run_detection")

    # Load current detection settings from the database
    settings = get_settings()

    # Read the image frame sent from the browser
    contents = await file.read()
    npimg = np.frombuffer(contents, np.uint8)
    frame = cv2.imdecode(npimg, cv2.IMREAD_COLOR)

    if frame is None:
        return {
            "error": "Camera frame not available"
        }

    # ========================================================
    # PEOPLE + OBJECT DETECTION
    # ========================================================
    try:
        people_count, object_counts = detect_people(
            frame,
            people_confidence=settings.people_confidence,
            object_confidence=settings.object_confidence
        )
    except Exception as e:
        people_count = "Error"
        object_counts = {}
        print("People Error:", e)

    # ========================================================
    # FACE DETECTION
    # ========================================================
    try:
        face_count = detect_faces(frame, confidence=settings.face_confidence)
    except Exception as e:
        face_count = "Error"
        print("Face Error:", e)

    # ========================================================
    # HAND DETECTION
    # ========================================================
    try:
        hand_count, hand_result = detect_hands(frame, confidence=settings.hand_confidence)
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
                    handedness,
                    angle_threshold=settings.finger_threshold
                )
    except Exception as e:
        print("Finger Error:", e)

    # ========================================================
    # BUILD OBJECT SUMMARY TEXT
    # ========================================================
    object_count = sum(object_counts.values()) if object_counts else 0
    object_details = ", ".join(f"{name}:{count}" for name, count in object_counts.items()) if object_counts else None

    # ========================================================
    # SAVE DETECTION RESULTS TO DATABASE
    # ========================================================
    log_detection(
        username=username,
        people=people_count,
        faces=face_count,
        hands=hand_count,
        fingers=finger_count,
        objects=object_count,
        object_details=object_details
    )

    # ========================================================
    # RETURN RESULTS
    # ========================================================
    return {
        "people": people_count,
        "faces": face_count,
        "hands": hand_count,
        "fingers": finger_count,
        "objects": object_counts
    }