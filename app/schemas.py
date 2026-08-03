from datetime import datetime
from pydantic import BaseModel,ConfigDict,EmailStr

class UserCreate(BaseModel):
    email: EmailStr

class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int 
    email: str
    created_at: datetime

class EventCreate(BaseModel):
    name: str
    total_tickets: int

class EventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    total_tickets: int
    remaining_tickets: int
    created_at: datetime

class PurchaseRequest(BaseModel):
    user_id: int


class TicketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    event_id: int
    user_id: int
    purchased_at: datetime