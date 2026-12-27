from sqlalchemy import inspect, text
from app.database import engine

inspector = inspect(engine)

columns = {
    column["name"]
    for column in inspector.get_columns("users")
}

with engine.begin() as connection:

    if "latitude" not in columns:
        connection.execute(
            text("ALTER TABLE users ADD COLUMN latitude FLOAT")
        )
        print("Added latitude column.")

    if "longitude" not in columns:
        connection.execute(
            text("ALTER TABLE users ADD COLUMN longitude FLOAT")
        )
        print("Added longitude column.")

print("User location migration completed successfully.")