-- PRODUCTS
CREATE TABLE IF NOT EXISTS products (
  id BIGSERIAL PRIMARY KEY,
  code_barres TEXT UNIQUE,
  nom TEXT,
  nom_generique TEXT,
  marque TEXT,
  brands_tags TEXT,
  image TEXT,
  score_nutritionnel TEXT,
  poids_unite TEXT,
  emballage TEXT,
  categories TEXT,
  pays_origine TEXT,
  fabricant TEXT,
  pays_commercialisation TEXT,
  distributeur TEXT,
  source TEXT,
  protides DOUBLE PRECISION,
  glucides DOUBLE PRECISION,
  lipides DOUBLE PRECISION,
  calories DOUBLE PRECISION,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

-- RECIPES
CREATE TABLE IF NOT EXISTS recipes (
  recipe_id BIGINT PRIMARY KEY,
  name TEXT,
  image TEXT,
  image_type TEXT,
  ready_in_minutes DOUBLE PRECISION,
  servings DOUBLE PRECISION,
  source_url TEXT,
  vegetarian BOOLEAN,
  vegan BOOLEAN,
  gluten_free BOOLEAN,
  dairy_free BOOLEAN,
  very_healthy BOOLEAN,
  cheap BOOLEAN,
  very_popular BOOLEAN,
  sustainable BOOLEAN,
  low_fodmap BOOLEAN,
  weightwatcher_smartpoints DOUBLE PRECISION,
  health_score DOUBLE PRECISION,
  spoonacular_score DOUBLE PRECISION,
  price_per_serving DOUBLE PRECISION,
  summary TEXT,
  cuisines TEXT,
  dish_types TEXT,
  diets TEXT,
  occasions TEXT,
  instructions_clean TEXT,
  calories DOUBLE PRECISION,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

-- INGREDIENTS (normalisé)
CREATE TABLE IF NOT EXISTS ingredients (
  ingredient_id BIGSERIAL PRIMARY KEY,
  name TEXT UNIQUE
);

-- RELATION recipe <-> ingredient
CREATE TABLE IF NOT EXISTS recipe_ingredients (
  recipe_id BIGINT REFERENCES recipes(recipe_id) ON DELETE CASCADE,
  ingredient_id BIGINT REFERENCES ingredients(ingredient_id) ON DELETE CASCADE,
  amount DOUBLE PRECISION,
  unit TEXT,
  original TEXT,
  PRIMARY KEY (recipe_id, ingredient_id, original)
);
