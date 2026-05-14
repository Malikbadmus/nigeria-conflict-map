"""
Universal location parser.
Reads every .txt file in raw/ and converts to KEY_LOCATIONS format.

File naming convention:
  raw/benue.txt   → state = "Benue"
  raw/kogi.txt    → state = "Kogi"
  raw/kaduna.txt  → state = "Kaduna"

Tab-separated format per line:
  LGA_name  Ward_name  Code  Community1; Community2; ...

Usage:
  # Parse all states and return entries list (used by seeder)
  from app.db.seeds.parse_locations import parse_all

  # Run standalone to preview output
  python -m app.db.seeds.parse_locations
"""

import os
import glob

RAW_DIR = os.path.join(os.path.dirname(__file__), "raw")


def parse_file(filepath: str) -> tuple[str, list[tuple]]:
    """
    Parse one state file.
    Returns (state_name, list of location tuples).
    Each tuple: (name, type, lga_name, state_name, [aliases])
    """
    state_name = os.path.splitext(
        os.path.basename(filepath)
    )[0].title()  # "benue.txt" → "Benue"

    entries = []
    seen    = set()

    with open(filepath, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue

            parts = line.split("\t")
            if len(parts) < 4:
                print(f"  ! Skipping line {line_num} in {filepath} "
                      f"(expected 4 columns, got {len(parts)})")
                continue

            lga_name        = parts[0].strip()
            ward_name       = parts[1].strip()
            communities_raw = parts[3].strip()

            communities = [
                c.strip() for c in communities_raw.split(";")
                if c.strip() and len(c.strip()) > 2
            ]

            # Ward headquarters → TOWN
            if ward_name not in seen:
                seen.add(ward_name)
                aliases = [ward_name.lower()]
                if "-" in ward_name:
                    aliases.append(ward_name.replace("-", " ").lower())
                entries.append(
                    (ward_name, "TOWN", lga_name, state_name, aliases)
                )

            # Communities → VILLAGE
            for community in communities:
                if community not in seen:
                    seen.add(community)
                    aliases = [community.lower()]
                    if "-" in community:
                        aliases.append(
                            community.replace("-", " ").lower()
                        )
                    entries.append(
                        (community, "VILLAGE", lga_name, state_name, aliases)
                    )

    return state_name, entries


def parse_all() -> list[tuple]:
    """
    Parse every .txt file in raw/ and return combined entries list.
    Called by the seeder.
    """
    all_entries = []
    files = sorted(glob.glob(os.path.join(RAW_DIR, "*.txt")))

    if not files:
        print(f"  ! No raw files found in {RAW_DIR}")
        return []

    for filepath in files:
        state_name, entries = parse_file(filepath)
        print(f"  Parsed {state_name}: {len(entries)} locations")
        all_entries.extend(entries)

    return all_entries


if __name__ == "__main__":
    print("Parsing all state files...\n")
    entries = parse_all()
    print(f"\nTotal: {len(entries)} location entries across all states")
    print("\nSample (first 5):")
    for e in entries[:5]:
        print(f"  {e}")
