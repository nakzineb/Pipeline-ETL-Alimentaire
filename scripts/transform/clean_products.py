import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw" / "products"
OUT_DIR = ROOT / "data" / "processed"
OUT_DIR.mkdir(parents=True, exist_ok=True)

OUT = OUT_DIR / "products_clean.csv"

def main():
    rows = []
    for fp in RAW_DIR.glob("*.json"):
        try:
            rows.append(json.loads(fp.read_text(encoding="utf-8")))
        except Exception:
            continue

    if not rows:
        raise RuntimeError("Aucun produit .json trouvé dans data/raw/products")

    df = pd.DataFrame(rows)

    # normalisation colonnes
    df.columns = (
        df.columns.str.strip().str.lower()
        .str.replace(" ", "_").str.replace("-", "_")
    )

    # types numériques safe
    for c in ["protides", "glucides", "lipides", "calories"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    # unique (barcode)
    if "code_barres" in df.columns:
        df = df.drop_duplicates(subset=["code_barres"], keep="last")

    df.to_csv(OUT, index=False, encoding="utf-8")
    print(f"✅ {OUT} ({len(df)} lignes)")

if __name__ == "__main__":
    main()
