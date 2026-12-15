
import sqlite3

DB_FILE = "data/geonames/geonames.db"



def search_location(
    name: str,
    country_code: str | None = None,
    limit: int = 10
):
    country_filter = ""
    params = [name, name, name]

    if country_code:
        country_filter = " AND country_code = ?"
        params = [
            name, country_code,
            name, country_code,
            name, country_code
        ]

    query = f"""
        WITH matches AS (
            SELECT geonameid, 1 AS priority
            FROM locations
            WHERE name = ? COLLATE NOCASE
              AND feature_class = 'P'
              {country_filter}

            UNION ALL

            SELECT geonameid, 2 AS priority
            FROM locations
            WHERE asciiname = ? COLLATE NOCASE
              AND feature_class = 'P'
              {country_filter}

            UNION ALL

            SELECT l.geonameid, 3 AS priority
            FROM alternate_names a
            JOIN locations l
                ON l.geonameid = a.geonameid
            WHERE a.alternate_name = ? COLLATE NOCASE
              AND l.feature_class = 'P'
              {country_filter}
        ),
        ranked_matches AS (
            SELECT geonameid, MIN(priority) AS priority
            FROM matches
            GROUP BY geonameid
        )
        SELECT
            l.geonameid,
            l.name,
            l.asciiname,
            l.latitude,
            l.longitude,
            l.feature_class,
            l.feature_code,
            l.country_code,
            l.population
        FROM ranked_matches m
        JOIN locations l
            ON l.geonameid = m.geonameid
        ORDER BY
            m.priority,
            CASE l.feature_code
                WHEN 'PPLC' THEN 1
                WHEN 'PPLA' THEN 2
                WHEN 'PPLA2' THEN 3
                WHEN 'PPLA3' THEN 4
                WHEN 'PPLA4' THEN 5
                WHEN 'PPL' THEN 6
                WHEN 'PPLX' THEN 7
                ELSE 8
            END,
            l.population DESC
        LIMIT ?
    """

    params.append(limit)

    with sqlite3.connect(DB_FILE) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(query, params).fetchall()

        return [dict(row) for row in rows]


if __name__ == "__main__":
    tests = [
        ("London", "GB"),
        ("Nablus", "PS"),
        ("Paris", "FR"),
        ("Napouse", "PS"),
        ("Shechem", "PS"),
        ("Nāblus", "PS"),
    ]

    for city, country in tests:
        print(f"\nSearching: {city}, {country}")

        results = search_location(city, country)

        for result in results:
            print(result)
