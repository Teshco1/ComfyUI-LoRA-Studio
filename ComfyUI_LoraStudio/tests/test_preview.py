import sys
from pathlib import Path

ROOT = Path(__file__).parent

sys.path.insert(0, str(ROOT))

from core.database import Database

db = Database()

print()

print("Asset Count:", len(db.list()))

if db.list():

    first = db.list()[0]

    asset = db.get(first)

    print(asset)