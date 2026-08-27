import bcrypt
from database import SessionLocal, User, init_db

init_db()

db = SessionLocal()

username = input("Enter admin username: ")
password = input("Enter admin password: ")
hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

existing = db.query(User).filter(User.username == username).first()
if existing:
    print("User already exists!")
else:
    new_user = User(username=username, password_hash=hashed, role="admin")
    db.add(new_user)
    db.commit()
    print(f"Admin user '{username}' created successfully.")

db.close()