from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime, timezone

app = FastAPI(title="EnCiK VPS Manager API", version="0.1.0")

# Na etapie developerskim frontend Vite działa na porcie 5173.
# Przed wdrożeniem produkcyjnym ogranicz CORS do właściwej domeny.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["*"],
)

@app.get("/api/health")
def health():
    return {
        "status": "online",
        "service": "EnCiK VPS Manager API",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

@app.get("/")
def root():
    return {"message": "EnCiK VPS Manager API", "docs": "/docs"}
