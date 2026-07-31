from fastapi import FastAPI

app = FastAPI(title="FlashTicket")

@app.get("/health")
def health_check():
    return {
        "message": "OK",
        "status": "healthy"
    }