"""
Seeder — inserts all states, LGAs, corridors and key locations into the DB.
Run once: python -m app.db.seeds.seeder
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))

from app.db.session import get_db
from app.db.models import State, LGA, Location, LocationLGA, LocationAlias
from app.db.seeds.seed_data import STATES_AND_LGAS, CORRIDORS
from app.db.seeds.parse_locations import parse_all


def seed_states_and_lgas(db):
    print("\n── Seeding states and LGAs...")
    state_map  = {}   # state_name  → State object
    lga_map    = {}   # (lga_name, state_name) → LGA object

    for entry in STATES_AND_LGAS:
        # Upsert state
        state = db.query(State).filter_by(name=entry["name"]).first()
        if not state:
            state = State(name=entry["name"], zone=entry["zone"])
            db.add(state)
            db.flush()
            print(f"  + State: {state.name}")
        state_map[entry["name"]] = state

        for lga_name in entry["lgas"]:
            lga = db.query(LGA).filter_by(
                name=lga_name, state_id=state.id
            ).first()
            if not lga:
                lga = LGA(name=lga_name, state_id=state.id)
                db.add(lga)
                db.flush()
            lga_map[(lga_name, entry["name"])] = lga

    print(f"  ✓ {len(state_map)} states, {len(lga_map)} LGAs ready")
    return state_map, lga_map


def seed_key_locations(db, lga_map):
    print("\n── Seeding key locations...")
    count = 0
    location_map = {}  # (name, lga_name, state_name) → Location object
    entries = parse_all()

    for name, loc_type, lga_name, state_name, aliases in entries:
        lga = lga_map.get((lga_name, state_name))
        if not lga:
            print(f"  ! Skipping '{name}' — LGA '{lga_name}' not found")
            continue

        location = db.query(Location).filter_by(name=name).first()
        if not location:
            location = Location(name=name, type=loc_type)
            db.add(location)
            db.flush()

            # Link to its LGA
            link = LocationLGA(location_id=location.id, lga_id=lga.id)
            db.add(link)
            count += 1

        # Add aliases
        for alias in aliases:
            exists = db.query(LocationAlias).filter_by(
                location_id=location.id, alias=alias.lower()
            ).first()
            if not exists:
                db.add(LocationAlias(
                    location_id=location.id,
                    alias=alias.lower()
                ))

        location_map[(name, lga_name, state_name)] = location

    print(f"  ✓ {count} key locations seeded")
    return location_map


def seed_corridors(db, lga_map):
    print("\n── Seeding corridors and highways...")
    count = 0

    for corridor_name, loc_type, lga_entries in CORRIDORS:
        location = db.query(Location).filter_by(name=corridor_name).first()
        if not location:
            location = Location(name=corridor_name, type=loc_type)
            db.add(location)
            db.flush()

            # Add corridor name as an alias (lowercased for matching)
            db.add(LocationAlias(
                location_id=location.id,
                alias=corridor_name.lower()
            ))

            # Link to every LGA it passes through
            for lga_name, state_name in lga_entries:
                lga = lga_map.get((lga_name, state_name))
                if lga:
                    link = LocationLGA(
                        location_id=location.id,
                        lga_id=lga.id
                    )
                    db.add(link)
                else:
                    print(f"  ! LGA not found for corridor: {lga_name}, {state_name}")

            count += 1
            print(f"  + Corridor: {corridor_name}")

    print(f"  ✓ {count} corridors seeded")


def run():
    print("=" * 50)
    print("  NIGERIA CONFLICT MAP — Seeding database")
    print("=" * 50)

    with get_db() as db:
        state_map, lga_map = seed_states_and_lgas(db)
        seed_key_locations(db, lga_map)
        seed_corridors(db, lga_map)

    print("\n" + "=" * 50)
    print("  Seeding complete")
    print("=" * 50)


if __name__ == "__main__":
    run()
