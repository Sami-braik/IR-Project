
import sqlite3
from pathlib import Path

DATA_FILE = Path("data/allCountries/allCountries.txt")
ALTERNATE_NAMES_FILE = Path("data/geonames/alternateNamesV2.txt")
DB_FILE = Path("data/geonames/geonames.db")


def create_database():
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_FILE) as conn:
        # Locations table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS locations (
                geonameid INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                asciiname TEXT,
                alternatenames TEXT,
                latitude REAL,
                longitude REAL,
                feature_class TEXT,
                feature_code TEXT,
                country_code TEXT,
                population INTEGER
            )
        """)

        # Locations indexes
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_location_name
            ON locations(name COLLATE NOCASE)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_location_ascii
            ON locations(asciiname COLLATE NOCASE)
        """)

        # Alternate names table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS alternate_names (
                alternate_name_id INTEGER PRIMARY KEY,
                geonameid INTEGER NOT NULL,
                language TEXT,
                alternate_name TEXT NOT NULL,
                is_preferred_name INTEGER DEFAULT 0,
                is_short_name INTEGER DEFAULT 0,
                is_colloquial INTEGER DEFAULT 0,
                is_historic INTEGER DEFAULT 0,
                FOREIGN KEY (geonameid)
                    REFERENCES locations(geonameid)
            )
        """)

        # Alternate names indexes
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_alternate_name
            ON alternate_names(alternate_name COLLATE NOCASE)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_alternate_geonameid
            ON alternate_names(geonameid)
        """)

    print("Database created successfully.")


def import_locations(batch_size=10_000):
    if not DATA_FILE.exists():
        raise FileNotFoundError(DATA_FILE)

    imported = 0
    batch = []

    with sqlite3.connect(DB_FILE) as conn:
        with DATA_FILE.open("r", encoding="utf-8") as file:

            for line in file:
                fields = line.rstrip("\n").split("\t")

                if len(fields) != 19:
                    continue

                try:
                    batch.append((
                        int(fields[0]),
                        fields[1],
                        fields[2],
                        fields[3],
                        float(fields[4]),
                        float(fields[5]),
                        fields[6],
                        fields[7],
                        fields[8],
                        int(fields[14]) if fields[14] else 0
                    ))
                except ValueError:
                    continue

                if len(batch) >= batch_size:
                    conn.executemany("""
                        INSERT OR IGNORE INTO locations
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, batch)

                    imported += len(batch)
                    batch.clear()

                    if imported % 100_000 == 0:
                        print(f"Processed: {imported:,}")

            if batch:
                conn.executemany("""
                    INSERT OR IGNORE INTO locations
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, batch)

                imported += len(batch)

    print(f"Import completed. Processed: {imported:,}")



def import_alternate_names(batch_size=10_000):
    if not ALTERNATE_NAMES_FILE.exists():
        raise FileNotFoundError(ALTERNATE_NAMES_FILE)

    processed = 0
    skipped = 0
    batch = []

    with sqlite3.connect(DB_FILE) as conn:
        # Enable foreign key validation
        conn.execute("PRAGMA foreign_keys = ON")

        with ALTERNATE_NAMES_FILE.open(
            "r",
            encoding="utf-8"
        ) as file:

            for line in file:
                fields = line.rstrip("\n").split("\t")

                if len(fields) != 10:
                    skipped += 1
                    continue

                try:
                    batch.append((
                        int(fields[0]),       # alternateNameId
                        int(fields[1]),       # geonameid
                        fields[2] or None,    # language
                        fields[3],            # alternate name
                        int(fields[4]) if fields[4] else 0,
                        int(fields[5]) if fields[5] else 0,
                        int(fields[6]) if fields[6] else 0,
                        int(fields[7]) if fields[7] else 0
                    ))

                except ValueError:
                    skipped += 1
                    continue

                if len(batch) >= batch_size:
                    conn.executemany("""
                        INSERT OR IGNORE INTO alternate_names
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, batch)

                    processed += len(batch)
                    batch.clear()

                    if processed % 100_000 == 0:
                        print(f"Processed: {processed:,}")

            if batch:
                conn.executemany("""
                    INSERT OR IGNORE INTO alternate_names
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, batch)

                processed += len(batch)

    print("Alternate names import completed.")
    print(f"Processed: {processed:,}")
    print(f"Skipped: {skipped:,}")

def import_alternate_names(batch_size=10_000):
    if not ALTERNATE_NAMES_FILE.exists():
        raise FileNotFoundError(ALTERNATE_NAMES_FILE)

    processed = 0
    skipped = 0
    batch = []

    with sqlite3.connect(DB_FILE) as conn:
        # Enable foreign key validation
        conn.execute("PRAGMA foreign_keys = ON")

        with ALTERNATE_NAMES_FILE.open(
            "r",
            encoding="utf-8"
        ) as file:

            for line in file:
                fields = line.rstrip("\n").split("\t")

                if len(fields) != 10:
                    skipped += 1
                    continue

                try:
                    batch.append((
                        int(fields[0]),       # alternateNameId
                        int(fields[1]),       # geonameid
                        fields[2] or None,    # language
                        fields[3],            # alternate name
                        int(fields[4]) if fields[4] else 0,
                        int(fields[5]) if fields[5] else 0,
                        int(fields[6]) if fields[6] else 0,
                        int(fields[7]) if fields[7] else 0
                    ))

                except ValueError:
                    skipped += 1
                    continue

                if len(batch) >= batch_size:
                    conn.executemany("""
                        INSERT OR IGNORE INTO alternate_names
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, batch)

                    processed += len(batch)
                    batch.clear()

                    if processed % 100_000 == 0:
                        print(f"Processed: {processed:,}")

            if batch:
                conn.executemany("""
                    INSERT OR IGNORE INTO alternate_names
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, batch)

                processed += len(batch)

    print("Alternate names import completed.")
    print(f"Processed: {processed:,}")
    print(f"Skipped: {skipped:,}")


if __name__ == "__main__":
    create_database()
    import_locations()
    import_alternate_names()