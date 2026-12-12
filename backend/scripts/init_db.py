from pathlib import Path
import sys

from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import connect

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
schema_path = Path(__file__).resolve().parents[1] / "schema.sql"

with connect() as connection:
    with connection.cursor() as cursor:
        cursor.execute(schema_path.read_text(encoding="utf-8"))

print("Database schema initialized.")
