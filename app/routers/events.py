import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Event, Ticket, User
from app.redis import redis_client
from app.schemas import EventCreate, EventRead, PurchaseRequest, TicketRead

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=EventRead, status_code=201)
def create_event(payload: EventCreate, db: Session = Depends(get_db)):
    event = Event(
        name=payload.name,
        total_tickets=payload.total_tickets,
        remaining_tickets=payload.total_tickets,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


@router.get("/{event_id}", response_model=EventRead)
def get_event(event_id: int, db: Session = Depends(get_db)):
    cache_key = f"event:{event_id}"
    cached_event = redis_client.get(cache_key)
    if cached_event:
        return json.loads(cached_event)

    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")

    event_data = EventRead.model_validate(event).model_dump(mode="json")
    redis_client.set(cache_key, json.dumps(event_data), ex=60)
    return event_data


@router.post(
    "/{event_id}/purchase",
    response_model=TicketRead,
    status_code=201,
)
def purchase_ticket(
    event_id: int,
    payload: PurchaseRequest,
    db: Session = Depends(get_db),
):
    lock_key = f"lock:event:{event_id}"
    cache_key = f"event:{event_id}"

    # Distributed lock across all FastAPI worker instances
    with redis_client.lock(lock_key, timeout=10):
        event = db.get(Event, event_id)
        if event is None:
            raise HTTPException(status_code=404, detail="Event not found")

        user = db.get(User, payload.user_id)
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")

        if event.remaining_tickets <= 0:
            raise HTTPException(status_code=409, detail="Sold out")

        event.remaining_tickets -= 1
        ticket = Ticket(event_id=event.id, user_id=user.id)
        db.add(ticket)
        db.commit()
        db.refresh(ticket)

        # Invalidate read cache so GET /events/{event_id} reflects updated remaining_tickets
        redis_client.delete(cache_key)

        return ticket
