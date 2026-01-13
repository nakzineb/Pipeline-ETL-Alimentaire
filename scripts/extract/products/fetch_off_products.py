import json
import time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = ROOT / "data" / "raw" / "products"
RAW_DIR.mkdir(parents=True, exist_ok=True)

BARCODES_FILE = RAW_DIR / "barcodes.txt"

BASE = "https://world.openfoodfacts.org/api/v2/product/{}"

def load_barcodes() -> list[str]:
    if not BARCODES_FILE.exists():
        raise FileNotFoundError(f"Introuvable: {BARCODES_FILE}\nAjoute tes barcodes dedans (1 par ligne).")
    lines = [l.strip() for l in BARCODES_FILE.read_text(encoding="utf-8").splitlines()]
    return [l for l in lines if l and l.isdigit()]

def fetch_product(barcode: str) -> dict | None:
    url = BASE.format(barcode)
    r = requests.get(url, timeout=30)
    if r.status_code != 200:
        return None
    data = r.json()
    if data.get("status") != 1:
        return None
    return data.get("product")

def minimal_product(p: dict, barcode: str) -> dict:
    nutr = p.get("nutriments", {}) or {}
    return {
        "code_barres": barcode,
        "nom": p.get("product_name"),
        "nom_generique": p.get("generic_name"),
        "marque": p.get("brands"),
        "brands_tags": ",".join(p.get("brands_tags", []) or []),
        "image": p.get("image_front_url") or p.get("image_url"),
        "score_nutritionnel": p.get("nutriscore_grade"),
        "poids_unite": p.get("quantity"),
        "emballage": p.get("packaging"),
        "categories": ",".join(p.get("categories_tags", []) or []),
        "pays_origine": p.get("origins"),
        "fabricant": p.get("manufacturing_places"),
        "pays_commercialisation": ",".join(p.get("countries_tags", []) or []),
        "distributeur": p.get("stores"),
        "source": f"https://world.openfoodfacts.org/product/{barcode}",
        "protides": nutr.get("proteins_100g"),
        "glucides": nutr.get("carbohydrates_100g"),
        "lipides": nutr.get("fat_100g"),
        "calories": nutr.get("energy-kcal_100g"),
    }

def main(delay=0.4):
    barcodes = load_barcodes()
    ok, ko = 0, 0

    for b in barcodes:
        out = RAW_DIR / f"{b}.json"
        if out.exists():
            print(f"SKIP {b} (déjà présent)")
            continue

        p = fetch_product(b)
        if not p:
            print(f"❌ introuvable: {b}")
            ko += 1
            continue

        cleaned = minimal_product(p, b)
        out.write_text(json.dumps(cleaned, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"✅ saved {b}.json")
        ok += 1
        time.sleep(delay)

    print(f"\nTerminé. OK={ok} / KO={ko}")

if __name__ == "__main__":
    main()
