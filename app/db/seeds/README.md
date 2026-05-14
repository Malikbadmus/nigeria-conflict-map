# Nigeria Conflict Map — Seeder Pipeline

This document explains how geographic data gets from raw research into the database.

---

## Overview

The seeder pipeline has one job: populate the database with every Nigerian state, LGA, town, village, road, and corridor that the ingestion pipeline will later match against when processing news articles.

It runs in three stages:

```
Stage 1 — States & LGAs        (from seed_data.py)
Stage 2 — Towns & Villages      (from raw/*.txt files via parse_locations.py)
Stage 3 — Corridors & Highways  (from seed_data.py)
```

---

## File Structure

```
app/db/seeds/
├── raw/
│   ├── benue.txt       ← raw ward/community data for Benue State
│   ├── kogi.txt        
│   └── kaduna.txt
│
├── seed_data.py        ← States, LGAs, and corridor definitions
├── parse_locations.py  ← Universal parser for raw/*.txt files
└── seeder.py           ← Orchestrates all three stages
```

---

## How to Run

Make sure your virtual environment is active and your `.env` file has a valid `DATABASE_URL`, then from the project root:

```bash
python -m app.db.seeds.seeder
```

The seeder is **idempotent** — safe to run multiple times. It checks whether each record already exists before inserting, so re-running it after adding new data will not create duplicates.

---

## Stage 1 — States and LGAs

**File:** `seed_data.py`  
**Variable:** `STATES_AND_LGAS`

This is a hardcoded list of all 36 Nigerian states plus the FCT, each with their geopolitical zone and a list of LGA names.

```python
{
    "name": "Kogi",
    "zone": "North Central",
    "lgas": [
        "Adavi", "Ajaokuta", "Ankpa", "Bassa", "Dekina",
        "Kabba-Bunu", "Lokoja", ...
    ],
},
```

**What gets inserted:**
- One row per state into the `states` table
- One row per LGA into the `lgas` table, linked to its state

**When to update:** Only if new LGAs are ever created by the government, which rarely happens. This list reflects the 774 LGAs in the 1999 Constitution.

---

## Stage 2 — Towns and Villages

**Files:** `raw/*.txt` → parsed by `parse_locations.py`

This is where your manual research feeds into the pipeline. Each state has its own `.txt` file in the `raw/` folder containing ward-level data.

### Raw File Format

Each line is tab-separated with four columns:

```
LGA_name    Ward_name    Code    Community1; Community2; Community3; ...
```

**Example (`raw/benue.txt`):**
```
Gwer East    Njiriv    971102    Abwa; Gbajimba; Taraku; Ringa; Shawa; ...
Kwande       Nanev     982101    Adikpo; Gever; Haanya; Ikyoor; Kende; ...
```

### What the Parser Does

`parse_locations.py` reads every `.txt` file in `raw/` and converts each line into two types of entries:

| Source | Becomes | Location Type |
|--------|---------|---------------|
| Ward name (column 2) | Primary location | `TOWN` |
| Each community (column 4) | Sub-location | `VILLAGE` |

It also auto-generates aliases for every hyphenated name. For example, `Tse-Agberagba` automatically gets the alias `tse agberagba` — so the pipeline catches both spellings when journalists write it either way.

**What gets inserted:**
- One row per town/village into the `locations` table
- One row per alias into the `location_aliases` table
- One row per location-LGA link into the `location_lgas` table

### Adding a New State

1. Research the state's wards and communities
2. Save the data as `raw/state_name.txt` (lowercase filename)
3. Format each line as: `LGA  Ward  Code  Community1; Community2; ...`
4. Re-run the seeder

The filename determines the state name. `raw/kaduna.txt` → state `"Kaduna"`.

No code changes required.

---

## Stage 3 — Corridors and Highways

**File:** `seed_data.py`  
**Variable:** `CORRIDORS`

Major Nigerian roads and highways are defined here. Unlike towns and villages which belong to a single LGA, corridors span multiple LGAs — this is the key architectural decision that allows someone to search "Lokoja-Okene Road" and get incidents from every LGA along that route.

```python
(
    "Lokoja-Okene Road",
    "ROAD",
    [
        ("Lokoja", "Kogi"),
        ("Adavi", "Kogi"),
        ("Okene", "Kogi"),
    ],
),
```

**What gets inserted:**
- One row into `locations` with type `ROAD` or `HIGHWAY`
- One row per LGA into `location_lgas` (the junction table)
- One alias entry into `location_aliases`

**When to update:** When you identify a new corridor that appears in security reporting. Common ones to add: state-specific rural roads mentioned frequently in incident reports.

---

## Database Tables Populated

```
states              ← 37 rows (36 states + FCT)
lgas                ← 774 rows
locations           ← towns + villages + corridors
location_lgas       ← links each location to one or more LGAs
location_aliases    ← alternate spellings for NLP matching
```

---

## How the Seeder Connects to the Pipeline

When the ingestion pipeline processes a news article, it extracts place names from the article text and looks them up in `location_aliases`. The alias table is the bridge between messy journalist language and your clean geographic data.

```
Article text: "attack near Tse-Agberagba in Konshisha"
       ↓
Pipeline extracts: "Tse-Agberagba", "Konshisha"
       ↓
Looks up in location_aliases: finds → locations.id → lgas.name = "Konshisha"
       ↓
Incident tagged to: Konshisha LGA, Benue State
```

The quality of your seed data directly determines the accuracy of your pipeline. The more complete your `raw/` files, the fewer incidents the pipeline misses.

---

## Verification Queries

After running the seeder, confirm everything loaded correctly:

```bash
# Count states
psql -U postgres -d conflict_map -c "SELECT COUNT(*) FROM states;"

# Count LGAs
psql -U postgres -d conflict_map -c "SELECT COUNT(*) FROM lgas;"

# Count locations
psql -U postgres -d conflict_map -c "SELECT COUNT(*) FROM locations;"

# Count aliases
psql -U postgres -d conflict_map -c "SELECT COUNT(*) FROM location_aliases;"

# Check a specific LGA's locations
psql -U postgres -d conflict_map -c "
  SELECT l.name, l.type
  FROM locations l
  JOIN location_lgas ll ON l.id = ll.location_id
  JOIN lgas lg ON ll.lga_id = lg.id
  WHERE lg.name = 'Kabba-Bunu'
  ORDER BY l.type, l.name;
"

# Check a corridor spans multiple LGAs
psql -U postgres -d conflict_map -c "
  SELECT lg.name AS lga, s.name AS state
  FROM location_lgas ll
  JOIN locations l ON ll.location_id = l.id
  JOIN lgas lg ON ll.lga_id = lg.id
  JOIN states s ON lg.state_id = s.id
  WHERE l.name = 'Lokoja-Okene Road';
"
```

---

## Common Issues

**"LGA not found" warning during seeding**  
The LGA name in your raw file doesn't exactly match the LGA name in `seed_data.py`. Check for spelling differences or hyphenation mismatches.

**Seeder runs but locations count is 0**  
The `raw/` folder is empty or the `.txt` files are not tab-separated. Open the file and confirm columns are separated by actual tab characters, not spaces.

**Duplicate key error**  
Should not happen since the seeder checks for existing records before inserting. If it does occur, it likely means two raw files have the same location name under different LGAs — review and reconcile.
