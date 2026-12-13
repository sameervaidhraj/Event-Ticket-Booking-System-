from datetime import datetime, timezone
from typing import Optional
import jwt
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import or_, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from .database import Base, engine, get_db
from .models import Booking, Event, User
from .schemas import BookingOut, BookingRequest, EventInput, EventOut, Login, Register, SeatRequest
from .security import ALGORITHM, SECRET_KEY, hash_password, make_token, verify_password

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Eventide | Ticket Booking API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


def current_user(authorization: Optional[str] = Header(default=None), db: Session = Depends(get_db)) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Sign in to continue")
    try:
        payload = jwt.decode(authorization[7:], SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(401, "Your session is invalid or expired")
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(401, "Account not found")
    return user


def admin_only(user: User = Depends(current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Admin access required")
    return user


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/auth/register", status_code=201)
def register(body: Register, db: Session = Depends(get_db)):
    # Public registration never grants administrative privileges. Create admins with scripts/create_admin.py.
    user = User(name=body.name.strip(), email=body.email.lower(), password_hash=hash_password(body.password), role="user")
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists")
    db.refresh(user)
    return {"access_token": make_token(user.id, user.role), "token_type": "bearer", "user": {"id": user.id, "name": user.name, "email": user.email, "role": user.role}}


@app.post("/api/auth/login")
def login(body: Login, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email.lower()).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Email or password is incorrect")
    return {"access_token": make_token(user.id, user.role), "token_type": "bearer", "user": {"id": user.id, "name": user.name, "email": user.email, "role": user.role}}


def upcoming(db: Session):
    return db.query(Event).filter(Event.starts_at >= datetime.now(timezone.utc)).order_by(Event.starts_at).all()


@app.get("/api/events", response_model=list[EventOut])
def list_events(db: Session = Depends(get_db)):
    return upcoming(db)


@app.get("/api/events/search", response_model=list[EventOut])
def search_events(q: str = "", category: str = "", venue: str = "", date_from: Optional[datetime] = None, date_to: Optional[datetime] = None, min_price: Optional[float] = Query(None, ge=0), max_price: Optional[float] = Query(None, ge=0), db: Session = Depends(get_db)):
    query = db.query(Event).filter(Event.starts_at >= datetime.now(timezone.utc))
    if q:
        query = query.filter(or_(Event.name.ilike(f"%{q}%"), Event.venue.ilike(f"%{q}%"), Event.category.ilike(f"%{q}%"), Event.code.ilike(f"%{q}%")))
    if category:
        query = query.filter(Event.category.ilike(category))
    if venue:
        query = query.filter(Event.venue.ilike(f"%{venue}%"))
    if date_from:
        query = query.filter(Event.starts_at >= date_from)
    if date_to:
        query = query.filter(Event.starts_at <= date_to)
    if min_price is not None:
        query = query.filter(Event.price >= min_price)
    if max_price is not None:
        query = query.filter(Event.price <= max_price)
    return query.order_by(Event.starts_at).all()


@app.post("/api/events", status_code=201, response_model=EventOut)
def create_event(body: EventInput, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    event = Event(**body.model_dump())
    db.add(event)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An event with this code already exists")
    db.refresh(event)
    return event


@app.put("/api/events/{event_id}", response_model=EventOut)
def update_event(event_id: int, body: EventInput, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    event = db.get(Event, event_id)
    if not event:
        raise HTTPException(404, "Event not found")
    for key, value in body.model_dump().items():
        setattr(event, key, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An event with this code already exists")
    db.refresh(event)
    return event


@app.delete("/api/events/{event_id}", status_code=204)
def delete_event(event_id: int, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    event = db.get(Event, event_id)
    if not event:
        raise HTTPException(404, "Event not found")
    if db.query(Booking).filter(Booking.event_id == event_id).first():
        raise HTTPException(409, "Events with booking history cannot be deleted")
    db.delete(event)
    db.commit()


@app.post("/api/events/{event_id}/add-seats", response_model=EventOut)
def add_seats(event_id: int, body: SeatRequest, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    event = db.get(Event, event_id)
    if not event:
        raise HTTPException(404, "Event not found")
    event.seats_available += body.seats
    db.commit()
    db.refresh(event)
    return event


@app.post("/api/events/{event_id}/book", response_model=BookingOut, status_code=201)
def book(event_id: int, body: BookingRequest, db: Session = Depends(get_db), user: User = Depends(current_user)):
    event = db.get(Event, event_id)
    if not event:
        raise HTTPException(404, "Event not found")
    if event.starts_at.replace(tzinfo=timezone.utc) <= datetime.now(timezone.utc):
        raise HTTPException(400, "This event has already started")
    if body.tickets > event.seats_available:
        raise HTTPException(400, "Not enough seats are available")
    changed = db.execute(update(Event).where(Event.id == event.id, Event.seats_available >= body.tickets).values(seats_available=Event.seats_available - body.tickets))
    if changed.rowcount != 1:
        db.rollback()
        raise HTTPException(400, "Not enough seats are available")
    booking = Booking(user_id=user.id, event_id=event.id, tickets=body.tickets, total_price=round(event.price * body.tickets, 2))
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return booking


@app.get("/api/bookings/me")
def my_bookings(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = db.query(Booking).filter(Booking.user_id == user.id).order_by(Booking.booked_at.desc()).all()
    return [{"id": b.id, "event_id": b.event_id, "event_name": b.event.name, "venue": b.event.venue, "starts_at": b.event.starts_at, "tickets": b.tickets, "total_price": b.total_price, "booked_at": b.booked_at, "status": b.status} for b in rows]


@app.post("/api/bookings/{booking_id}/cancel")
def cancel_booking(booking_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    booking = db.get(Booking, booking_id)
    if not booking:
        raise HTTPException(404, "Booking not found")
    if booking.user_id != user.id:
        raise HTTPException(403, "You can only cancel your own bookings")
    if booking.status == "cancelled":
        raise HTTPException(400, "This booking has already been cancelled")
    if booking.event.starts_at.replace(tzinfo=timezone.utc) <= datetime.now(timezone.utc):
        raise HTTPException(400, "Bookings cannot be cancelled after the event starts")
    changed = db.execute(update(Booking).where(Booking.id == booking.id, Booking.status == "confirmed").values(status="cancelled"))
    if changed.rowcount != 1:
        db.rollback()
        raise HTTPException(400, "This booking has already been cancelled")
    db.execute(update(Event).where(Event.id == booking.event_id).values(seats_available=Event.seats_available + booking.tickets))
    db.commit()
    return {"message": "Booking cancelled and seats returned"}
