from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base, engine
import app.models  # registers User, Event, Ticket on Base.metadata


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="FlashTicket", lifespan=lifespan)


@app.get("/health")
def health_check():
    return {
        "message": "OK",
        "status": "healthy"
    }
