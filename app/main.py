from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base, engine
import app.models  # registers User, Event, Ticket on Base.metadata
from app.routers import events, users


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="FlashTicket", lifespan=lifespan)
app.include_router(users.router)
app.include_router(events.router)


@app.get("/health")
def health_check():
    return {
        "message": "OK",
        "status": "healthy"
    }
