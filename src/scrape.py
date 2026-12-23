from datetime import datetime, timedelta, timezone
import html
import logging
import os

import psycopg
import requests

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

URL = "https://techcrunch.com/wp-json/wp/v2/posts"
DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/techcrunch")
HEADER = {"User-Agent": "BG_Agent"}
CREATE_DATE = """
CREATE TABLE IF NOT EXISTS dim_date (
    date_jour DATE PRIMARY KEY,
    annee INT NOT NULL,
    mois INT NOT NULL,
    jour INT NOT NULL
)
"""

CREATE_ARTICLES = """
CREATE TABLE IF NOT EXISTS articles (
    id BIGINT PRIMARY KEY,
    title TEXT NOT NULL,
    author TEXT,
    categories TEXT[] NOT NULL,
    tags TEXT[] NOT NULL,
    published_at TIMESTAMP NOT NULL,
    published_date DATE REFERENCES dim_date(date_jour),
    link TEXT NOT NULL,
    added_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
)
"""

CREATE_PIPELINES_RUNS = """
CREATE TABLE IF NOT EXISTS pipelines_runs (
    id SERIAL PRIMARY KEY,
    ran_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    fetched_count INT NOT NULL,
    inserted_count INT NOT NULL
)
"""


def main():
    cutoff = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
    params = {"per_page": 20, "after": cutoff, "_embed": "author,wp:term"}


    response = requests.get(URL, params=params, headers=HEADER, timeout=(10, 45))
    response.raise_for_status()

    seen = set()
    rows = []

    for post in response.json():
        article_id = post.get("id")
        title = html.unescape((post.get("title") or {}).get("rendered", "")).strip()
        pub = post.get("date_gmt", "")
        link = post.get("link", "")

        # quality test 
        if not isinstance(article_id, int) or not title or not link.startswith("http"):
            continue
        if pub < cutoff or article_id in seen:
            continue

        emb = post.get("_embedded", {})
        author = (post.get("yoast_head_json") or {}).get("author") or ", ".join(a["name"] for a in emb.get("author", []) if isinstance(a, dict) and a.get("name")) or None

        terms = [t for g in emb.get("wp:term", []) if isinstance(g, list) for t in g if isinstance(t, dict)]
        categories = [html.unescape(t["name"]) for t in terms if t.get("taxonomy") == "category" and t.get("name")]
        tags = [html.unescape(t["name"]) for t in terms if t.get("taxonomy") == "post_tag" and t.get("name")]

        seen.add(article_id)
        rows.append((article_id, title, author, categories, tags, pub, pub[:10], link))

    if not rows:
        logging.warning("[WARNING] - No articles found")
        return

    dates = {(r[6], int(r[6][:4]), int(r[6][5:7]), int(r[6][8:10])) for r in rows}

    with psycopg.connect(DB_URL) as conn, conn.cursor() as c:
        c.execute(CREATE_DATE)
        c.execute(CREATE_ARTICLES)
        c.execute(CREATE_PIPELINES_RUNS)

        c.executemany(
            "INSERT INTO dim_date VALUES (%s, %s, %s, %s) ON CONFLICT (date_jour) DO NOTHING",
            dates,)

        inserted = 0
        for row in rows:
            c.execute(
                """
                INSERT INTO articles (id, title, author, categories, tags, published_at, published_date, link)
                VALUES (%s, %s, %s, %s, %s, %s, %s::date, %s)
                ON CONFLICT (id) DO NOTHING
                """,
                row,
            )
            inserted += c.rowcount

        c.execute(
            "INSERT INTO pipelines_runs (fetched_count, inserted_count) VALUES (%s, %s)",
            (len(rows), inserted),)
        conn.commit()

    logging.info("%s fetched, %s inserted.", len(rows), inserted)


if __name__ == "__main__":
    main()