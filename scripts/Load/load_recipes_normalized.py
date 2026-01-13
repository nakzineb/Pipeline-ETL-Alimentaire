import os
import sys
from pathlib import Path
import pandas as pd
import psycopg 
from dotenv import load_dotenv

# Windows: console en utf-8 (optionnel)
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = ROOT / ".env"

# ✅ charge UNE fois et force utf-8 + override
load_dotenv(ENV_PATH, encoding="utf-8", override=True)

# ✅ IMPORTANT: psycopg2/libpq lit aussi les variables PG* -> on les purge
for k in list(os.environ.keys()):
    if k.startswith("PG"):
        os.environ.pop(k, None)

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = os.getenv("DB_PORT", "5433")
DB_NAME = os.getenv("DB_NAME", "fil_rouge_v2")
DB_USER = os.getenv("DB_USER", "zineb")
#DB_PASSWORD = os.getenv("DB_PASSWORD", "zineb_pwd")

PROCESSED = ROOT / "data" / "processed"
RECIPES_CSV = PROCESSED / "recipes_clean.csv"
INGREDIENTS_CSV = PROCESSED / "ingredients.csv"
RECIPE_ING_CSV = PROCESSED / "recipe_ingredients.csv"



def connect():
    # ✅ force libpq à parler UTF-8
    os.environ["PGCLIENTENCODING"] = "UTF8"
    os.environ["LANG"] = "C"
    os.environ["LC_ALL"] = "C"

    return psycopg.connect(
        host=DB_HOST,
        port=int(DB_PORT),
        dbname=DB_NAME,
        user=DB_USER,
        connect_timeout=5,
        options="-c client_encoding=UTF8",
    )



def copy_csv(conn, table_name: str, csv_path: Path):
    df = pd.read_csv(csv_path)
    # snake_case (si besoin)
    df.columns = (
        df.columns.str.strip().str.lower().str.replace(" ", "_").str.replace("-", "_")
    )

    tmp = csv_path.parent / f".tmp_{csv_path.name}"
    df.to_csv(tmp, index=False)

    cols = ", ".join([f'"{c}"' for c in df.columns])

    with conn.cursor() as cur:
        cur.execute(f'TRUNCATE TABLE "{table_name}" RESTART IDENTITY;')
        sql = f'COPY "{table_name}" ({cols}) FROM STDIN WITH (FORMAT csv, HEADER true, DELIMITER \',\', QUOTE \'"\');'
        with open(tmp, "r", encoding="utf-8") as f:
            cur.copy_expert(sql, f)

    conn.commit()
    tmp.unlink(missing_ok=True)


def main():
    for p in [RECIPES_CSV, INGREDIENTS_CSV, RECIPE_ING_CSV]:
        if not p.exists():
            raise FileNotFoundError(f"Introuvable: {p} (lance le transform d'abord)")

    conn = connect()

    with conn.cursor() as cur:
        # 1) recipes
        cur.execute("""
        CREATE TABLE IF NOT EXISTS recipes (
          recipe_id BIGINT PRIMARY KEY,
          title TEXT,
          image TEXT,
          source_url TEXT,
          ready_in_minutes BIGINT,
          servings BIGINT,
          health_score DOUBLE PRECISION,
          spoonacular_score DOUBLE PRECISION,
          price_per_serving DOUBLE PRECISION,
          vegetarian BOOLEAN,
          vegan BOOLEAN,
          gluten_free BOOLEAN,
          dairy_free BOOLEAN,
          very_healthy BOOLEAN,
          cheap BOOLEAN,
          very_popular BOOLEAN,
          sustainable BOOLEAN,
          low_fodmap BOOLEAN,
          cuisines TEXT,
          dish_types TEXT,
          diets TEXT,
          summary TEXT,
          instructions TEXT,
          created_at TIMESTAMPTZ DEFAULT NOW(),
          updated_at TIMESTAMPTZ DEFAULT NOW()
        );
        """)

        # 2) ingredients
        cur.execute("""
        CREATE TABLE IF NOT EXISTS ingredients (
          ingredient_id BIGINT PRIMARY KEY,
          ingredient_name TEXT
        );
        """)

        # 3) recipe_ingredients
        cur.execute("""
        CREATE TABLE IF NOT EXISTS recipe_ingredients (
          recipe_id BIGINT NOT NULL REFERENCES recipes(recipe_id) ON DELETE CASCADE,
          ingredient_id BIGINT NOT NULL REFERENCES ingredients(ingredient_id),
          amount DOUBLE PRECISION,
          unit TEXT,
          original TEXT,
          aisle TEXT,
          consistency TEXT,
          PRIMARY KEY (recipe_id, ingredient_id)
        );
        """)

    conn.commit()

    print("— COPY recipes")
    copy_csv(conn, "recipes", RECIPES_CSV)
    print("— COPY ingredients")
    copy_csv(conn, "ingredients", INGREDIENTS_CSV)
    print("— COPY recipe_ingredients")
    copy_csv(conn, "recipe_ingredients", RECIPE_ING_CSV)

    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM recipes;")
        print("✅ recipes:", cur.fetchone()[0])
        cur.execute("SELECT COUNT(*) FROM ingredients;")
        print("✅ ingredients:", cur.fetchone()[0])
        cur.execute("SELECT COUNT(*) FROM recipe_ingredients;")
        print("✅ recipe_ingredients:", cur.fetchone()[0])

    conn.close()
    print("🎉 LOAD recettes normalisées terminé.")


if __name__ == "__main__":
    main()
