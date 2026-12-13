"""Create or promote an administrator without exposing role assignment publicly."""
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.database import Base, SessionLocal, engine
from app.models import User
from app.security import hash_password

Base.metadata.create_all(bind=engine)
email = input("Admin email: ").strip().lower()
name = input("Admin name: ").strip() or "Eventide Admin"
password = getpass.getpass("Password (8+ characters): ")
if len(password) < 8:
    raise SystemExit("Password must be at least 8 characters.")
with SessionLocal() as db:
    account = db.query(User).filter(User.email == email).first()
    if account:
        account.role = "admin"
        account.password_hash = hash_password(password)
        account.name = name
    else:
        db.add(User(name=name, email=email, role="admin", password_hash=hash_password(password)))
    db.commit()
print(f"Administrator ready: {email}")
