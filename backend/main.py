from fastapi import FastAPI, Depends
from users import router as users_router
from sqlalchemy.orm import Session
from restaurants import router as restaurants_router
from cart import router as cart_router
from database import Base, engine, get_db
from models import Restaurant, Dish
from orders import router as orders_router
from chat import router as chat_router

from fastapi.middleware.cors import CORSMiddleware

Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform",
    version="1.0.0"
)
app.include_router(users_router)
app.include_router(restaurants_router)
app.include_router(cart_router)
app.include_router(orders_router)
app.include_router(chat_router)
app.add_middleware(
    CORSMiddleware,

    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],

    allow_credentials=True,

    allow_methods=["*"],

    allow_headers=["*"]
)
@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie",
        "status": "running"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/api/stats")
def get_stats(db: Session = Depends(get_db)):

    return {
        "restaurants": db.query(Restaurant).count(),

        "dishes": db.query(Dish).count(),

        "open_restaurants": db.query(Restaurant).filter_by(
            is_open=True
        ).count(),

        "closed_restaurants": db.query(Restaurant).filter_by(
            is_open=False
        ).count(),

        "vegetarian_dishes": db.query(Dish).filter_by(
            veg_type="veg"
        ).count(),

        "nonvegetarian_dishes": db.query(Dish).filter_by(
            veg_type="nonveg"
        ).count(),

        "egg_dishes": db.query(Dish).filter_by(
            veg_type="egg"
        ).count()
    }