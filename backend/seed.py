import json
from pathlib import Path

from database import Base, engine, SessionLocal
from models import Restaurant, Dish


BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"


def seed_database():

    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:

        # Load restaurants

        with open(
            DATASET_DIR / "restaurants.json",
            "r",
            encoding="utf-8"
        ) as file:
            restaurants = json.load(file)

        # Load dishes

        with open(
            DATASET_DIR / "dishes.json",
            "r",
            encoding="utf-8"
        ) as file:
            dishes = json.load(file)

        # Insert restaurants

        for restaurant in restaurants:
            db.merge(Restaurant(**restaurant))

        db.flush()

        # Insert dishes

        for dish in dishes:
            db.merge(Dish(**dish))

        db.commit()

        print("\nDatabase initialized successfully!")
        print("Restaurants:", db.query(Restaurant).count())
        print("Dishes:", db.query(Dish).count())

        print(
            "Open restaurants:",
            db.query(Restaurant).filter_by(
                is_open=True
            ).count()
        )

        print(
            "Closed restaurants:",
            db.query(Restaurant).filter_by(
                is_open=False
            ).count()
        )

    except Exception as e:
        db.rollback()
        print("Error:", e)
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()