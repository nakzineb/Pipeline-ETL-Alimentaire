import os
import json
from pathlib import Path
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[3]
load_dotenv(ROOT / ".env") 
RAW_DIR = ROOT / "data" / "raw" / "recipes"
RAW_DIR.mkdir(parents=True, exist_ok=True)

BASE = "https://api.spoonacular.com"
API_KEY = os.getenv("API_KEY")

def search_ids(query: str, total: int = 50, batch: int = 20) -> list[int]:
    if not API_KEY:
        raise ValueError("API_KEY manquante (export API_KEY=...)")

    ids: list[int] = []
    offset = 0

    while len(ids) < total:
        take = min(batch, total - len(ids))
        url = f"{BASE}/recipes/complexSearch"
        params = {
            "apiKey": API_KEY,
            "query": query,
            "number": take,
            "offset": offset,
        }
        r = requests.get(url, params=params, timeout=30)
        r.raise_for_status()
        data = r.json()

        results = data.get("results", [])
        if not results:
            break

        ids.extend([int(x["id"]) for x in results if "id" in x])
        offset += take

    return ids

def save_ids(query: str, ids: list[int]) -> Path:
    path = RAW_DIR / f"search_{query.lower().replace(' ', '_')}_ids.json"
    path.write_text(json.dumps({"query": query, "ids": ids}, indent=2), encoding="utf-8")
    return path

def main(query="chicken", total=60, batch=20):
    ids = search_ids(query=query, total=total, batch=batch)
    p = save_ids(query, ids)
    print(f"✅ {len(ids)} ids saved => {p}")

if __name__ == "__main__":
    main()
