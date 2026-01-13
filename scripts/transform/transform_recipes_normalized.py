"""
TRANSFORM - Recipes (Spoonacular) -> CSV normalisés

Input:
  data/raw/recipes/details/recipe_*.json

Output:
  data/processed/recipes_clean.csv
  data/processed/ingredients.csv
  data/processed/recipe_ingredients.csv

Objectif:
- 1 table recipes (infos recette)
- 1 table ingredients (référentiel d'ingrédients, unique)
- 1 table recipe_ingredients (jointure n-n recette <-> ingrédients)
"""

from __future__ import annotations
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]  # projet/
RAW_DETAILS = ROOT / "data" / "raw" / "recipes" / "details"
PROCESSED = ROOT / "data" / "processed"
PROCESSED.mkdir(parents=True, exist_ok=True)

RECIPES_CSV = PROCESSED / "recipes_clean.csv"
INGREDIENTS_CSV = PROCESSED / "ingredients.csv"
RECIPE_ING_CSV = PROCESSED / "recipe_ingredients.csv"


def strip_html(text: Optional[str]) -> Optional[str]:
    if text is None:
        return None
    # enlève tags HTML simples
    text = re.sub(r"<[^>]+>", " ", str(text))
    text = re.sub(r"\s+", " ", text).strip()
    return text or None


def safe_join_list(v: Any) -> Optional[str]:
    if v is None:
        return None
    if isinstance(v, list):
        # liste de strings
        return ", ".join([str(x) for x in v if x is not None]).strip() or None
    return str(v).strip() or None


def load_recipe_jsons() -> List[Dict[str, Any]]:
    if not RAW_DETAILS.exists():
        raise FileNotFoundError(f"Introuvable: {RAW_DETAILS} (mets tes recipe_*.json dedans)")

    files = sorted(RAW_DETAILS.glob("recipe_*.json"))
    if not files:
        raise FileNotFoundError(f"Aucun fichier recipe_*.json trouvé dans {RAW_DETAILS}")

    data = []
    for fp in files:
        try:
            data.append(json.loads(fp.read_text(encoding="utf-8")))
        except Exception as e:
            print(f"⚠️ skip {fp.name}: {e}")
    return data


def normalize_one_recipe(r: Dict[str, Any]) -> Dict[str, Any]:
    # champs principaux (tu peux en ajouter)
    return {
        "recipe_id": r.get("id"),
        "title": r.get("title"),
        "image": r.get("image"),
        "source_url": r.get("sourceUrl"),
        "ready_in_minutes": r.get("readyInMinutes"),
        "servings": r.get("servings"),
        "health_score": r.get("healthScore"),
        "spoonacular_score": r.get("spoonacularScore"),
        "price_per_serving": r.get("pricePerServing"),
        "vegetarian": r.get("vegetarian"),
        "vegan": r.get("vegan"),
        "gluten_free": r.get("glutenFree"),
        "dairy_free": r.get("dairyFree"),
        "very_healthy": r.get("veryHealthy"),
        "cheap": r.get("cheap"),
        "very_popular": r.get("veryPopular"),
        "sustainable": r.get("sustainable"),
        "low_fodmap": r.get("lowFodmap"),
        "cuisines": safe_join_list(r.get("cuisines")),
        "dish_types": safe_join_list(r.get("dishTypes")),
        "diets": safe_join_list(r.get("diets")),
        "summary": strip_html(r.get("summary")),
        "instructions": strip_html(r.get("instructions")),
    }


def extract_ingredients(r: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Retourne liste d'items jointure recipe_ingredients:
      - recipe_id
      - ingredient_id (spoonacular id)
      - name
      - original
      - amount
      - unit
      - aisle
    """
    out = []
    recipe_id = r.get("id")
    for ing in (r.get("extendedIngredients") or []):
        out.append({
            "recipe_id": recipe_id,
            "ingredient_id": ing.get("id"),
            "ingredient_name": (ing.get("nameClean") or ing.get("name")),
            "original": ing.get("original"),
            "amount": ing.get("amount"),
            "unit": ing.get("unit"),
            "aisle": ing.get("aisle"),
            "consistency": ing.get("consistency"),
        })
    return out


def main():
    print("=== TRANSFORM RECIPES (normalized) ===")
    recipes_raw = load_recipe_jsons()
    print(f"Fichiers recettes chargés: {len(recipes_raw)}")

    # 1) table recipes
    recipes_rows = [normalize_one_recipe(r) for r in recipes_raw]
    df_recipes = pd.DataFrame(recipes_rows)

    # typage simple
    for col in ["recipe_id", "ready_in_minutes", "servings"]:
        if col in df_recipes.columns:
            df_recipes[col] = pd.to_numeric(df_recipes[col], errors="coerce").astype("Int64")

    for col in ["health_score", "spoonacular_score", "price_per_serving"]:
        if col in df_recipes.columns:
            df_recipes[col] = pd.to_numeric(df_recipes[col], errors="coerce")

    # 2) ingrédients + jointure
    join_rows: List[Dict[str, Any]] = []
    for r in recipes_raw:
        join_rows.extend(extract_ingredients(r))

    df_join = pd.DataFrame(join_rows)

    # nettoyage / typage join
    if not df_join.empty:
        df_join["recipe_id"] = pd.to_numeric(df_join["recipe_id"], errors="coerce").astype("Int64")
        df_join["ingredient_id"] = pd.to_numeric(df_join["ingredient_id"], errors="coerce").astype("Int64")
        df_join["amount"] = pd.to_numeric(df_join["amount"], errors="coerce")

        # normaliser nom ingrédient
        df_join["ingredient_name"] = (
            df_join["ingredient_name"]
            .astype(str)
            .str.strip()
            .str.lower()
        )
        df_join.loc[df_join["ingredient_name"].isin(["none", "nan", ""]), "ingredient_name"] = None

    # table ingredients (référentiel unique)
    if df_join.empty:
        df_ing = pd.DataFrame(columns=["ingredient_id", "ingredient_name"])
    else:
        df_ing = (
            df_join[["ingredient_id", "ingredient_name"]]
            .dropna(subset=["ingredient_name"])
            .drop_duplicates(subset=["ingredient_id"])
            .sort_values("ingredient_id")
            .reset_index(drop=True)
        )

    # table recipe_ingredients (jointure)
    if df_join.empty:
        df_recipe_ing = pd.DataFrame(columns=["recipe_id", "ingredient_id", "amount", "unit", "original", "aisle", "consistency"])
    else:
        df_recipe_ing = (
            df_join[["recipe_id", "ingredient_id", "amount", "unit", "original", "aisle", "consistency"]]
            .dropna(subset=["recipe_id", "ingredient_id"])
            .reset_index(drop=True)
        )

    # sauvegarde
    df_recipes.to_csv(RECIPES_CSV, index=False, encoding="utf-8")
    df_ing.to_csv(INGREDIENTS_CSV, index=False, encoding="utf-8")
    df_recipe_ing.to_csv(RECIPE_ING_CSV, index=False, encoding="utf-8")

    print(f"✅ recipes => {RECIPES_CSV} ({len(df_recipes)} lignes)")
    print(f"✅ ingredients => {INGREDIENTS_CSV} ({len(df_ing)} lignes)")
    print(f"✅ recipe_ingredients => {RECIPE_ING_CSV} ({len(df_recipe_ing)} lignes)")
    print("\nAperçu recipes:")
    print(df_recipes.head(3))
    print("\nAperçu ingredients:")
    print(df_ing.head(3))
    print("\nAperçu recipe_ingredients:")
    print(df_recipe_ing.head(3))


if __name__ == "__main__":
    main()
