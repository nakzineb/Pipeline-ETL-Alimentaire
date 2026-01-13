import os
from pathlib import Path
import psycopg2

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"
SCHEMA_SQL = ROOT / "database" / "schema.sql"

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "fil_rouge")
DB_USER = os.getenv("DB_USER", "filrouge")
#DB_PASSWORD = os.getenv("DB_PASSWORD", "filrouge_pwd")

def connect():
    return psycopg2.connect(
        host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, #password=DB_PASSWORD
    )

def run_schema(conn):
    sql = SCHEMA_SQL.read_text(encoding="utf-8")
    with conn.cursor() as cur:
        cur.execute(sql)
    conn.commit()

def copy_csv(conn, table: str, csv_path: Path, columns: list[str]):
    with conn.cursor() as cur:
        cur.execute(f'TRUNCATE TABLE "{table}" RESTART IDENTITY CASCADE;')
        col_list = ", ".join([f'"{c}"' for c in columns])
        copy_sql = f'COPY "{table}" ({col_list}) FROM STDIN WITH (FORMAT csv, HEADER true, DELIMITER \',\', QUOTE \'"\');'
        with open(csv_path, "r", encoding="utf-8") as f:
            cur.copy_expert(copy_sql, f)
    conn.commit()

def main():
    conn = connect()

    print("1) Apply schema.sql")
    run_schema(conn)

    # PRODUCTS
    products_csv = PROCESSED / "products_clean.csv"
    if products_csv.exists():
        print("2) Load products")
        copy_csv(conn, "products", products_csv, [
            "code_barres","nom","nom_generique","marque","brands_tags","image","score_nutritionnel",
            "poids_unite","emballage","categories","pays_origine","fabricant","pays_commercialisation",
            "distributeur","source","protides","glucides","lipides","calories"
        ])
    else:
        print(f"⚠️ Missing {products_csv}")

    # RECIPES
    recipes_csv = PROCESSED / "recipes_clean.csv"
    if recipes_csv.exists():
        print("3) Load recipes")
        copy_csv(conn, "recipes", recipes_csv, [
            "recipe_id","nom","image","imagetype","ready_in_minutes","servings","source_url",
            "vegetarian","vegan","glutenfree","dairyfree","veryhealthy","cheap","verypopular",
            "sustainable","lowfodmap","weightwatchersmartpoints","spoonacular_score",
            "cuisines","dishtypes","diets","occasions","summary","instructions_clean","calories"
        ])
    else:
        print(f"⚠️ Missing {recipes_csv}")

    # INGREDIENTS
    ing_csv = PROCESSED / "ingredients.csv"
    if ing_csv.exists():
        print("4) Load ingredients")
        copy_csv(conn, "ingredients", ing_csv, ["ingredient_id","name"])
    else:
        print(f"⚠️ Missing {ing_csv}")

    # RECIPE_INGREDIENTS
    rel_csv = PROCESSED / "recipe_ingredients.csv"
    if rel_csv.exists():
        print("5) Load recipe_ingredients")
        copy_csv(conn, "recipe_ingredients", rel_csv, ["recipe_id","ingredient_id","amount","unit","original"])
    else:
        print(f"⚠️ Missing {rel_csv}")

    # quick checks
    with conn.cursor() as cur:
        for t in ["products","recipes","ingredients","recipe_ingredients"]:
            cur.execute(f'SELECT COUNT(*) FROM "{t}";')
            print(f"✅ {t}: {cur.fetchone()[0]} lignes")

    conn.close()
    print("\n🎉 LOAD terminé.")

if __name__ == "__main__":
    main()
