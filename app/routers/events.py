from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Event, Ticket, User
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
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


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
    # Intentionally naive read-modify-write — no SELECT FOR UPDATE.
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
    return ticket
