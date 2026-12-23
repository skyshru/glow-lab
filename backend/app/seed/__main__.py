"""Command line:  python -m app.seed [--reset] [--seed N]"""

import argparse

from ..db import Base, engine
from ..db import SessionLocal
from . import SEED, ensure_studies, seed_database

parser = argparse.ArgumentParser(description="Seed the Glow Lab database with FICTIONAL mock data.")
parser.add_argument("--reset", action="store_true", help="drop all tables and re-create the data")
parser.add_argument("--seed", type=int, default=SEED, help=f"random seed (default {SEED})")
args = parser.parse_args()

Base.metadata.create_all(bind=engine)
done = seed_database(reset=args.reset, seed=args.seed)
with SessionLocal() as db:
    studies_added = ensure_studies(db)
if done:
    print("Seeded mock data.")
else:
    print("Added the studies." if studies_added else "Database already has data. Use --reset to rebuild it.")
