"""Populate a fresh local database with upcoming sample events."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.database import Base, SessionLocal, engine
from app.models import Event

Base.metadata.create_all(bind=engine)
now = datetime.now(timezone.utc)
samples = [
    {"code": "EVT-JAZZ-01", "name": "After Hours: A Jazz Session", "venue": "The Blue Note Room", "category": "concert", "starts_at": now + timedelta(days=4), "price": 38, "seats_available": 42, "description": "Warm brass, close tables, and a set that takes its time.", "image_url": "https://images.unsplash.com/photo-1511192336575-5a79af67a629?auto=format&fit=crop&w=1000&q=85"},
    {"code": "EVT-IDEAS-02", "name": "Small Ideas, Big Futures", "venue": "The Foundry Hall", "category": "conference", "starts_at": now + timedelta(days=9), "price": 24, "seats_available": 76, "description": "A bright afternoon of curious minds and unexpected connections.", "image_url": "https://images.unsplash.com/photo-1475721027785-f74eccf877e2?auto=format&fit=crop&w=1000&q=85"},
    {"code": "EVT-STAGE-03", "name": "The Last Light on Mercer Street", "venue": "Mercer Playhouse", "category": "theatre", "starts_at": now + timedelta(days=15), "price": 52, "seats_available": 18, "description": "An intimate, funny and tender new story told after dark.", "image_url": "https://images.unsplash.com/photo-1503095396549-807759245b35?auto=format&fit=crop&w=1000&q=85"},
    {"code": "EVT-RUN-04", "name": "City Lights 10K", "venue": "Riverside Promenade", "category": "sports", "starts_at": now + timedelta(days=22), "price": 18, "seats_available": 120, "description": "A friendly evening run with the river and skyline for company.", "image_url": "https://images.unsplash.com/photo-1461896836934-ffe607ba8211?auto=format&fit=crop&w=1000&q=85"},
]
with SessionLocal() as db:
    inserted = 0
    for sample in samples:
        if not db.query(Event).filter_by(code=sample["code"]).first():
            db.add(Event(**sample))
            inserted += 1
    db.commit()
print(f"Added {inserted} sample events.")
