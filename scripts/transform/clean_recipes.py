import json
import re
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw" / "recipes"
OUT_DIR = ROOT / "data" / "processed"
OUT_DIR.mkdir(parents=True, exist_ok=True)

RECIPES_OUT = OUT_DIR / "recipes_clean.csv"
ING_OUT = OUT_DIR / "ingredients.csv"
REL_OUT = OUT_DIR / "recipe_ingredients.csv"

def clean_html(text: str | None) -> str | None:
    if not text:
        return None
    text = re.sub(r"<[^>]+>", "", text)   # remove html tags
    return text.strip()

def extract_calories(recipe: dict) -> float | None:
    # spoonacular nutrition: nutrition -> nutrients list
    nutr = (recipe.get("nutrition") or {}).get("nutrients") or []
    for x in nutr:
        if (x.get("name") or "").lower() == "calories":
            try:
                return float(x.get("amount"))
            except Exception:
                return None
    return None

def main():
    recipes_rows = []
    ingredients_map: dict[str, int] = {}   # name -> id
    rel_rows = []

    for fp in RAW_DIR.glob("*.json"):
        # ignore search_*.json
        if fp.name.startswith("search_"):
            continue
        try:
            r = json.loads(fp.read_text(encoding="utf-8"))
        except Exception:
            continue

        recipe_id = r.get("id")
        if not recipe_id:
            continue

        recipes_rows.append({
            "recipe_id": int(recipe_id),
            "nom": r.get("title"),
            "image": r.get("image"),
            "imagetype": r.get("imageType"),
            "ready_in_minutes": r.get("readyInMinutes"),
            "servings": r.get("servings"),
            "source_url": r.get("sourceUrl"),
            "vegetarian": r.get("vegetarian"),
            "vegan": r.get("vegan"),
            "glutenfree": r.get("glutenFree"),
            "dairyfree": r.get("dairyFree"),
            "veryhealthy": r.get("veryHealthy"),
            "cheap": r.get("cheap"),
            "verypopular": r.get("veryPopular"),
            "sustainable": r.get("sustainable"),
            "lowfodmap": r.get("lowFodmap"),
            "weightwatchersmartpoints": r.get("weightWatcherSmartPoints"),
            "spoonacular_score": r.get("spoonacularScore"),
            "cuisines": ",".join(r.get("cuisines", []) or []),
            "dishtypes": ",".join(r.get("dishTypes", []) or []),
            "diets": ",".join(r.get("diets", []) or []),
            "occasions": ",".join(r.get("occasions", []) or []),
            "summary": clean_html(r.get("summary")),
            "instructions_clean": clean_html(r.get("instructions")),
            "calories": extract_calories(r),
        })

        # --- normalize ingredients
        for ing in r.get("extendedIngredients", []) or []:
            name = (ing.get("name") or "").strip().lower()
            if not name:
                continue

            if name not in ingredients_map:
                ingredients_map[name] = len(ingredients_map) + 1

            rel_rows.append({
                "recipe_id": int(recipe_id),
                "ingredient_id": ingredients_map[name],
                "amount": ing.get("amount"),
                "unit": ing.get("unit"),
                "original": ing.get("original")
            })

    if not recipes_rows:
        raise RuntimeError("Aucune recette .json trouvée dans data/raw/recipes")

    df_rec = pd.DataFrame(recipes_rows)
    df_rel = pd.DataFrame(rel_rows)

    df_ing = pd.DataFrame([
        {"ingredient_id": i, "name": n} for n, i in ingredients_map.items()
    ]).sort_values("ingredient_id")

    # types
    for c in ["ready_in_minutes", "servings", "weightwatchersmartpoints"]:
        if c in df_rec.columns:
            df_rec[c] = pd.to_numeric(df_rec[c], errors="coerce").astype("Int64")

    df_rec["spoonacular_score"] = pd.to_numeric(df_rec["spoonacular_score"], errors="coerce")
    df_rec["calories"] = pd.to_numeric(df_rec["calories"], errors="coerce")

    df_rel["amount"] = pd.to_numeric(df_rel["amount"], errors="coerce")

    # save
    df_rec.to_csv(RECIPES_OUT, index=False, encoding="utf-8")
    df_ing.to_csv(ING_OUT, index=False, encoding="utf-8")
    df_rel.to_csv(REL_OUT, index=False, encoding="utf-8")

    print(f"✅ {RECIPES_OUT} ({len(df_rec)} recipes)")
    print(f"✅ {ING_OUT} ({len(df_ing)} ingredients)")
    print(f"✅ {REL_OUT} ({len(df_rel)} recipe_ingredients)")

if __name__ == "__main__":
    main()
