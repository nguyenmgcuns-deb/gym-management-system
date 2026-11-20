import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, exercises, gym, users, water, weight, workouts
from app.database import engine, Base, SessionLocal
from app.seed import seed_exercises

Base.metadata.create_all(bind=engine)
db = SessionLocal()
try:
    seed_exercises(db)
finally:
    db.close()

app = FastAPI(title="Gym Tracker API")

# Only these websites may call the API from a browser (comma-separated in .env).
# The token travels in the Authorization header, not in cookies, so credentials stay off.
DEFAULT_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173"
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", DEFAULT_ORIGINS).split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(workouts.router)
app.include_router(exercises.router)
app.include_router(gym.router)
app.include_router(water.router)
app.include_router(weight.router)

@app.get("/")
def health_check():
    return {"status": "ok"}
