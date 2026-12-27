import json
from pathlib import Path
from app.database import Base, engine, SessionLocal
from app.models import Restaurant, Dish

DATA = Path(__file__).parent / "data"


def seed():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # Avoid deleting or duplicating existing catalogue data.
        if db.query(Restaurant).first():
            print("Catalogue already exists. Skipping seed.")
            return

        restaurants = json.loads(
            (DATA / "restaurants.json").read_text(encoding="utf-8")
        )
        dishes = json.loads(
            (DATA / "dishes.json").read_text(encoding="utf-8")
        )

        db.bulk_insert_mappings(Restaurant, restaurants)
        db.bulk_insert_mappings(Dish, dishes)
        db.commit()

        print(
            f"Seeded {len(restaurants)} restaurants "
            f"and {len(dishes)} dishes."
        )
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()