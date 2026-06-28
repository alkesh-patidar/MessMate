from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine, Base
from app.routers import auth, marketplace, subscriptions, meals, menu, feedback, delivery, ai_analytics
from app.config import settings

# Create all tables (in case we didn't seed, but we will seed)
Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.PROJECT_NAME, version="1.0")

# Setup CORS to allow React frontend (running on port 5173 or * locally) to make requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In development, allow all origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all APIRouters
app.include_router(auth.router)
app.include_router(marketplace.router)
app.include_router(subscriptions.router)
app.include_router(meals.router)
app.include_router(menu.router)
app.include_router(feedback.router)
app.include_router(delivery.router)
app.include_router(ai_analytics.router)

@app.get("/")
def read_root():
    return {"message": "Welcome to MessMate API", "docs_url": "/docs"}
