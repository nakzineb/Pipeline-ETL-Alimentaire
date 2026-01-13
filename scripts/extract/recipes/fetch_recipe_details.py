import os
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
import requests
from dotenv import load_dotenv



ROOT = Path(__file__).resolve().parents[3]
load_dotenv()
RAW_RECIPES_DIR = ROOT / "data" / "raw" / "recipes"
DETAILS_DIR = RAW_RECIPES_DIR / "details"
DETAILS_DIR.mkdir(parents=True, exist_ok=True)

BASE = "https://api.spoonacular.com"
API_KEY = os.getenv("API_KEY")


def load_ids(path: Path) -> List[int]:
    if not path.exists():
        raise FileNotFoundError(f"Introuvable: {path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    ids = payload.get("ids", [])
    if not isinstance(ids, list) or not ids:
        raise ValueError("Le fichier JSON ne contient pas 'ids' ou la liste est vide.")
    return [int(x) for x in ids]


def fetch_recipe_information(recipe_id: int, timeout: int = 30) -> Dict[str, Any]:
    url = f"{BASE}/recipes/{recipe_id}/information"
    params = {"apiKey": API_KEY, "includeNutrition": True}
    r = requests.get(url, params=params, timeout=timeout)
    r.raise_for_status()
    return r.json()


def save_recipe_json(recipe_id: int, data: Dict[str, Any]) -> Path:
    out = DETAILS_DIR / f"recipe_{recipe_id}.json"
    out.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return out


def already_done(recipe_id: int) -> bool:
    return (DETAILS_DIR / f"recipe_{recipe_id}.json").exists()


def main(
    ids_file: Optional[str] = None,
    sleep_s: float = 1.0,
    max_items: Optional[int] = None,
    retry: int = 3,
) -> None:
    if not API_KEY:
        raise ValueError("API_KEY manquante. Mets-la dans .env puis relance le terminal.")

    # Par défaut: prend le dernier fichier search_*_ids.json si tu ne passes rien
    if ids_file:
        ids_path = Path(ids_file)
        if not ids_path.is_absolute():
            ids_path = ROOT / ids_file
    else:
        candidates = sorted(RAW_RECIPES_DIR.glob("search_*_ids.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not candidates:
            raise FileNotFoundError("Aucun fichier search_*_ids.json trouvé dans data/raw/recipes/")
        ids_path = candidates[0]

    ids = load_ids(ids_path)
    if max_items:
        ids = ids[:max_items]

    print(f"📄 IDs source: {ids_path}")
    print(f"📦 Total IDs à récupérer: {len(ids)}")
    print(f"📁 Sortie: {DETAILS_DIR}")

    ok = 0
    skipped = 0
    failed: List[int] = []

    for i, rid in enumerate(ids, start=1):
        if already_done(rid):
            skipped += 1
            print(f"[{i}/{len(ids)}] ⏭️  déjà présent: {rid}")
            continue

        attempt = 0
        while attempt < retry:
            attempt += 1
            try:
                data = fetch_recipe_information(rid)
                save_recipe_json(rid, data)
                ok += 1
                title = data.get("title", "")
                print(f"[{i}/{len(ids)}] ✅ {rid}  {title}")
                break
            except requests.HTTPError as e:
                status = e.response.status_code if e.response is not None else None
                # 402 souvent = quota Spoonacular
                if status == 402:
                    print(f"[{i}/{len(ids)}] ⛔ Quota/plan Spoonacular (402). Stop.")
                    raise
                if status == 429:
                    wait = max(5, int(sleep_s * 5))
                    print(f"[{i}/{len(ids)}] 🕒 Rate limit (429). Pause {wait}s puis retry ({attempt}/{retry})")
                    time.sleep(wait)
                else:
                    print(f"[{i}/{len(ids)}] ⚠️ HTTP {status} pour {rid} (retry {attempt}/{retry})")
                    time.sleep(max(1, sleep_s))
            except Exception as e:
                print(f"[{i}/{len(ids)}] ⚠️ Erreur {rid}: {e} (retry {attempt}/{retry})")
                time.sleep(max(1, sleep_s))
        else:
            failed.append(rid)

        time.sleep(sleep_s)

    print("\n📊 Résumé")
    print(f"✅ OK: {ok}")
    print(f"⏭️ Skipped: {skipped}")
    print(f"❌ Failed: {len(failed)}")
    if failed:
        (RAW_RECIPES_DIR / "failed_recipe_ids.json").write_text(
            json.dumps({"failed": failed}, indent=2), encoding="utf-8"
        )
        print(f"➡️ Liste des failed sauvée dans data/raw/recipes/failed_recipe_ids.json")


if __name__ == "__main__":
    main()
