from sqlalchemy import create_engine, Column, Integer, String, DateTime, Float
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime

DATABASE_URL = "sqlite:///./app.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, default="operator")  # admin / operator / viewer
    created_at = Column(DateTime, default=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, nullable=False)
    action = Column(String, nullable=False)       # e.g. "login", "logout", "run_detection"
    details = Column(String, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)


class DetectionLog(Base):
    __tablename__ = "detection_logs"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, nullable=False)
    people_count = Column(Integer, default=0)
    face_count = Column(Integer, default=0)
    hand_count = Column(Integer, default=0)
    finger_count = Column(Integer, default=0)
    object_count = Column(Integer, default=0)
    object_details = Column(String, nullable=True)   # e.g. "backpack:2, cell phone:1"
    timestamp = Column(DateTime, default=datetime.utcnow)


class Settings(Base):
    __tablename__ = "settings"

    # Singleton row: we always use id=1
    id = Column(Integer, primary_key=True, index=True)
    camera_resolution = Column(String, default="1280x720")   # e.g. "640x480", "1280x720", "1920x1080"
    people_confidence = Column(Float, default=0.5)           # YOLO confidence threshold for person detection
    object_confidence = Column(Float, default=0.5)           # YOLO confidence threshold for other objects (bags, phones, etc)
    face_confidence = Column(Float, default=0.5)             # MediaPipe face detector threshold
    hand_confidence = Column(Float, default=0.5)             # MediaPipe hand detector threshold
    finger_threshold = Column(Float, default=160.0)          # Finger-straightness angle threshold (degrees)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


def init_db():
    Base.metadata.create_all(bind=engine)

    # Ensure the singleton settings row exists
    db = SessionLocal()
    existing = db.query(Settings).filter(Settings.id == 1).first()
    if not existing:
        db.add(Settings(id=1))
        db.commit()
    db.close()


def get_settings():
    """
    Returns the current Settings row (creates default if missing).
    """
    db = SessionLocal()
    settings = db.query(Settings).filter(Settings.id == 1).first()
    if not settings:
        settings = Settings(id=1)
        db.add(settings)
        db.commit()
        db.refresh(settings)
    db.close()
    return settings


def update_settings(camera_resolution=None, people_confidence=None, object_confidence=None, face_confidence=None, hand_confidence=None, finger_threshold=None):
    """
    Updates the singleton settings row. Only provided fields are changed.
    """
    db = SessionLocal()
    settings = db.query(Settings).filter(Settings.id == 1).first()
    if not settings:
        settings = Settings(id=1)
        db.add(settings)

    if camera_resolution is not None:
        settings.camera_resolution = camera_resolution
    if people_confidence is not None:
        settings.people_confidence = people_confidence
    if object_confidence is not None:
        settings.object_confidence = object_confidence
    if face_confidence is not None:
        settings.face_confidence = face_confidence
    if hand_confidence is not None:
        settings.hand_confidence = hand_confidence
    if finger_threshold is not None:
        settings.finger_threshold = finger_threshold

    db.commit()
    db.close()


def log_action(username: str, action: str, details: str = None):
    """
    Records an event into the audit_logs table.
    """
    db = SessionLocal()
    entry = AuditLog(username=username, action=action, details=details)
    db.add(entry)
    db.commit()
    db.close()

def log_detection(username: str, people=0, faces=0, hands=0, fingers=0, objects=0, object_details=None):
    """
    Records one detection run's results into the detection_logs table.
    object_details: optional text summary, e.g. "backpack:2, cell phone:1"
    """
    db = SessionLocal()
    entry = DetectionLog(
        username=username,
        people_count=people if isinstance(people, int) else 0,
        face_count=faces if isinstance(faces, int) else 0,
        hand_count=hands if isinstance(hands, int) else 0,
        finger_count=fingers if isinstance(fingers, int) else 0,
        object_count=objects,
        object_details=object_details
    )
    db.add(entry)
    db.commit()
    db.close()