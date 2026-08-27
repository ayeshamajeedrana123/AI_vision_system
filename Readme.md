# AI Vision Detection System

A computer vision dashboard for real-time people, face, hand, finger, and object detection — with role-based access control, analytics, and admin-configurable detection thresholds.

## Features

- **Live camera-based detection**: people, faces, hands, finger gestures, and common carried objects (backpack, phone, laptop, bottle, etc.)
- **Role-Based Access Control (RBAC)**: Admin / Operator / Viewer roles with different page and feature access
- **Analytics dashboard**: cumulative stats, 7-day activity chart, and per-run breakdown (stored in database)
- **Audit logs**: tracks logins, detection runs, user management actions, and settings changes
- **User management**: admins can create, promote/demote, and delete users directly from the browser
- **Configurable settings**: camera resolution and per-model detection confidence thresholds, adjustable live without touching code

## Tech Stack

- **Backend**: FastAPI, SQLAlchemy, SQLite
- **Detection**: Ultralytics YOLO (people + object detection), MediaPipe (face + hand detection), custom angle-based finger counting
- **Frontend**: Jinja2 templates, vanilla JavaScript, Chart.js
- **Auth**: Session-based login with bcrypt password hashing

## Setup

1. **Clone/download the project, then create a virtual environment:**
   ```
   python -m venv venv
   venv\Scripts\activate      # Windows
   source venv/bin/activate   # macOS/Linux
   ```

2. **Install dependencies:**
   ```
   pip install -r requirements.txt
   ```

3. **Create a `.env` file** in the project root with a real secret key:
   ```
   SECRET_KEY=replace-this-with-a-long-random-string
   ```

4. **Download required model files** and place them in a `models/` folder:
   - `models/blaze_face_short_range.tflite` (MediaPipe face detector)
   - `models/hand_landmarker.task` (MediaPipe hand landmarker)
   - YOLO weights (`yolo11l.pt`) will auto-download on first run if not already present

5. **Run the server:**
   ```
   uvicorn app:app --reload
   ```
   The app will be available at `http://127.0.0.1:8000`

6. **First run**: the database (`app.db`) and all tables (including default settings) are created automatically on startup via `init_db()`. Create your first admin account using your existing account-creation method (e.g. `admin.py`, if you still have one), then use the Users page in-browser from then on.

## User Roles

| Role | Dashboard | Analytics | Users | Settings | Audit Logs |
|---|---|---|---|---|---|
| **Admin** | Full (view + run detection) | View | Full access | Full access | View |
| **Operator** | Full (view + run detection) | View | No access | No access | No access |
| **Viewer** | View only (no detection controls) | View | No access | No access | No access |

## Settings

Admins can tune the following from the **Settings** page, without editing code:

- **Camera resolution**: 640×480 / 1280×720 / 1920×1080
- **People detection confidence**: YOLO threshold for counting people
- **Object detection confidence**: YOLO threshold for counting carried objects (bags, phones, etc.) — independent from people confidence
- **Face detection confidence**: MediaPipe threshold for face detection
- **Hand detection confidence**: MediaPipe threshold for hand detection
- **Finger straightness threshold**: angle (in degrees) a finger must exceed to be counted as "extended"

Changes take effect on the next detection run (and next camera start, for resolution) — no server restart needed.

## Project Structure

```
app.py                  # FastAPI routes
auth.py                 # Login, session, and role-check helpers
database.py             # SQLAlchemy models + DB helper functions
detection/
  people.py             # YOLO: people + object detection
  face.py                # MediaPipe: face detection
  hand.py                 # MediaPipe: hand detection
  finger.py                # Angle-based finger counting
templates/              # Jinja2 HTML templates
static/                 # CSS and JavaScript
models/                 # MediaPipe model files (not included — see Setup)
app.db                  # SQLite database (auto-created on first run)
```

## Notes

- Detection runs on manually captured frames (triggered by "Run Detection"), not continuous video streaming — this keeps compute cost low and matches the app's intended use as an on-demand analysis tool rather than live surveillance.
- The YOLO model (`yolo11l.pt`) is pretrained on the COCO dataset (80 general object classes). The app filters this down to "person" plus a curated set of commonly-carried objects rather than all 80 classes, to keep results relevant.