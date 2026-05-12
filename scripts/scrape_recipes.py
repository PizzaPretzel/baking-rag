#!/usr/bin/env python3
"""
Baking RAG - Recipe Scraper
Extracts recipes via JSON-LD schema first, CSS selectors as fallback.
"""

import json
import re
import time
from pathlib import Path
import requests
from bs4 import BeautifulSoup

OUTPUT_DIR = Path(__file__).parent.parent / "data" / "raw"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

RECIPES = [
    {
        "id": "soft-pretzels",
        "url": "https://www.foodnetwork.com/recipes/alton-brown/homemade-soft-pretzels-recipe-1948242",
        "source": "Food Network",
        "personal_notes": None,
        "manual": {
            "title": "Homemade Soft Pretzels (Alton Brown)",
            "description": "Alton Brown's classic soft pretzel recipe with a baking soda bath for that distinctive chewy crust and deep brown color.",
            "ingredients": [
                "1 1/2 cups warm water (110–115°F)",
                "1 tablespoon sugar",
                "2 teaspoons kosher salt",
                "1 package active dry yeast (2 1/4 teaspoons)",
                "4 1/2 cups all-purpose flour",
                "2 oz unsalted butter, melted",
                "Vegetable oil for pan",
                "10 cups water (for baking soda bath)",
                "2/3 cup baking soda",
                "1 large egg yolk + 1 tablespoon water (egg wash)",
                "Pretzel or coarse salt for topping",
            ],
            "instructions": [
                "Combine warm water, sugar, and kosher salt in bowl of stand mixer. Sprinkle yeast on top and let sit 5 minutes until foamy.",
                "Add flour and butter. Mix with dough hook on low until combined, then medium for 4–5 minutes until dough is smooth and pulls away from bowl.",
                "Clean bowl and coat with oil. Place dough inside, cover with plastic wrap, and let rise in warm spot 50–55 minutes until doubled.",
                "Preheat oven to 450°F. Line baking sheets with parchment and spray with oil.",
                "Bring 10 cups water and baking soda to rolling boil in wide pot.",
                "Divide dough into 8 equal pieces. Roll each into 24-inch rope. Shape into pretzel.",
                "Boil pretzels in baking soda bath 30 seconds per side. Place on prepared baking sheets.",
                "Brush with egg wash and sprinkle with salt.",
                "Bake 12–14 minutes until dark golden brown.",
            ],
            "tips": [
                "The baking soda bath is what gives pretzels their characteristic chewy crust and flavor.",
                "Don't skip the salt on top — it's essential.",
                "Water should be exactly 110-115°F to activate yeast without killing it.",
            ],
        },
    },
    {
        "id": "kouign-amann",
        "url": "https://www.allrecipes.com/recipe/271049/kouign-amann/",
        "source": "AllRecipes",
        "personal_notes": None,
        "manual": {
            "title": "Kouign Amann",
            "description": "Kouign Amann (pronounced KWEEN ah-MAHN) is a Breton cake made from bread dough, generously buttered and sugared to create a caramelized, flaky, sweet and salty pastry. One of Vince's signature bakes.",
            "ingredients": [
                "1 cup warm water (105–115°F)",
                "2 1/4 teaspoons active dry yeast (1 packet)",
                "1 tablespoon white sugar",
                "3 cups all-purpose flour",
                "1 teaspoon salt",
                "1 cup (2 sticks / 226g) cold unsalted butter",
                "1 cup granulated sugar",
                "1/2 teaspoon flaky sea salt",
            ],
            "instructions": [
                "Dissolve yeast and 1 tablespoon sugar in warm water. Let sit 5–10 minutes until frothy.",
                "Mix flour and salt in stand mixer with dough hook. Add yeast mixture and mix on medium until smooth, about 5 minutes.",
                "Place dough in lightly oiled bowl, cover, and rise 1 hour until doubled.",
                "Meanwhile, pound cold butter between parchment into a 6-inch square. Keep chilled.",
                "Punch down dough. On floured surface, roll into 10-inch square.",
                "Place butter block in center. Fold dough over butter like an envelope.",
                "Roll into rectangle. Sprinkle 1/3 of the sugar. Fold into thirds (letter fold). Chill 30 min.",
                "Repeat fold with another 1/3 sugar. Chill 30 min.",
                "Repeat one more fold with remaining sugar. Chill 30 min.",
                "Preheat oven to 400°F. Butter a 9-inch cake pan generously.",
                "Roll dough to fit pan. Transfer to pan. Sprinkle with flaky salt. Let rest 15 min.",
                "Bake 30–35 minutes until deep caramel color. Immediately invert onto wire rack.",
                "Cool slightly before serving — caramel is extremely hot.",
            ],
            "tips": [
                "The caramel will bubble up and look like it might burn — this is correct. You want deep caramelization.",
                "Invert immediately after baking or the caramel will stick to the pan.",
                "Don't skip the chilling steps — cold butter is essential for proper lamination.",
                "This is one of Vince's favorite and most practiced bakes.",
            ],
        },
    },
    {
        "id": "bakers-croissants",
        "url": "https://www.kingarthurbaking.com/recipes/bakers-croissants-recipe",
        "source": "King Arthur Baking",
        "personal_notes": "Personal modification: Egg and water amount reduced to 385 grams total (combined) as the original recipe is significantly overhydrated. This adjustment produces a much better dough consistency.",
        "manual": None,
    },
    {
        "id": "cinnamon-apple-twist-bread",
        "url": "https://www.kingarthurbaking.com/recipes/cinnamon-apple-twist-bread-recipe",
        "source": "King Arthur Baking",
        "personal_notes": None,
        "manual": None,
    },
    {
        "id": "chocolate-babka",
        "url": "https://cooking.nytimes.com/recipes/1018045-chocolate-babka",
        "source": "NYT Cooking",
        "personal_notes": None,
        "manual": None,
    },
    {
        "id": "cinnamon-star-bread",
        "url": "https://www.kingarthurbaking.com/recipes/cinnamon-star-bread-recipe",
        "source": "King Arthur Baking",
        "personal_notes": None,
        "manual": None,
    },
    {
        "id": "chocolate-fudge-brownies",
        "url": "https://www.whatkatysaid.com/gooey-chocolate-fudge-brownies/",
        "source": "What Katy Said",
        "personal_notes": None,
        "manual": None,
    },
    {
        "id": "biscotti",
        "url": "https://sugarspunrun.com/biscotti/",
        "source": "Sugar Spun Run",
        "personal_notes": None,
        "manual": None,
    },
    {
        "id": "japanese-cheesecake",
        "url": "https://www.modernasianbaking.com/recipes/the-best-japanese-cheesecake-recipe",
        "source": "Modern Asian Baking",
        "personal_notes": None,
        "manual": None,
    },
    {
        "id": "melon-pan",
        "url": "https://www.justonecookbook.com/melon-pan/",
        "source": "Just One Cookbook",
        "personal_notes": None,
        "manual": None,
    },
    {
        "id": "english-muffins",
        "url": "https://www.kingarthurbaking.com/recipes/bread-flour-english-muffins-recipe",
        "source": "King Arthur Baking",
        "personal_notes": None,
        "manual": None,
    },
    {
        "id": "pastry-cream",
        "url": "https://www.kingarthurbaking.com/recipes/pastry-cream-creme-patissiere-recipe",
        "source": "King Arthur Baking",
        "personal_notes": None,
        "manual": None,
    },
    {
        "id": "berry-cream-tart",
        "url": "https://www.kingarthurbaking.com/recipes/berry-cream-tart-recipe",
        "source": "King Arthur Baking",
        "personal_notes": None,
        "manual": None,
    },
    {
        "id": "chocolate-marshmallow-teacakes",
        "url": "https://www.shadesofcinnamon.com/paul-hollywoods-chocolate-marshmallow-teacakes/",
        "source": "Shades of Cinnamon (GBBO - Paul Hollywood)",
        "personal_notes": None,
        "manual": None,
    },
    {
        "id": "opera-cake",
        "url": "https://thegreatbritishbakeoff.co.uk/recipes/all/paul-hollywoods-opera-cake/",
        "source": "Great British Bake Off (Paul Hollywood)",
        "personal_notes": None,
        "manual": None,
    },
    {
        "id": "chocolate-cake-roll",
        "url": "https://sallysbakingaddiction.com/chocolate-cake-roll/",
        "source": "Sally's Baking Addiction",
        "personal_notes": None,
        "manual": None,
    },
    {
        "id": "super-crumb-coffee-cake",
        "url": "https://sallysbakingaddiction.com/super-crumb-coffee-cake/",
        "source": "Sally's Baking Addiction",
        "personal_notes": None,
        "manual": None,
    },
]


def clean_text(text):
    return re.sub(r'\s+', ' ', text).strip()


def fetch_page(url):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
        return resp.text
    except Exception as e:
        print(f"  ❌ Fetch error: {e}")
        return None


def extract_jsonld_recipe(soup):
    """Try to extract recipe from JSON-LD structured data."""
    scripts = soup.find_all("script", type="application/ld+json")
    for script in scripts:
        if not script.string:
            continue
        try:
            data = json.loads(script.string)
            # Handle @graph wrapper
            if isinstance(data, dict) and "@graph" in data:
                data = data["@graph"]
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict) and item.get("@type") == "Recipe":
                        return parse_jsonld_recipe(item)
            elif isinstance(data, dict) and data.get("@type") == "Recipe":
                return parse_jsonld_recipe(data)
        except Exception:
            continue
    return None


def parse_jsonld_recipe(data):
    """Parse a JSON-LD Recipe object into our schema."""
    result = {}

    result["title"] = data.get("name", "")
    result["description"] = clean_text(data.get("description", ""))[:800]

    # Ingredients
    ingredients = data.get("recipeIngredient", [])
    result["ingredients"] = [clean_text(i) for i in ingredients if i]

    # Instructions
    instructions_raw = data.get("recipeInstructions", [])
    instructions = []
    if isinstance(instructions_raw, str):
        instructions = [clean_text(instructions_raw)]
    elif isinstance(instructions_raw, list):
        for item in instructions_raw:
            if isinstance(item, str):
                instructions.append(clean_text(item))
            elif isinstance(item, dict):
                # HowToStep or HowToSection
                if item.get("@type") == "HowToSection":
                    for step in item.get("itemListElement", []):
                        if isinstance(step, dict):
                            instructions.append(clean_text(step.get("text", "")))
                else:
                    text = item.get("text", item.get("name", ""))
                    if text:
                        instructions.append(clean_text(text))

    result["instructions"] = [i for i in instructions if i]

    # Tips from comments or notes
    tips = []
    result["tips"] = tips

    return result


def extract_css_fallback(soup):
    """CSS selector fallback for sites without JSON-LD."""
    result = {}

    # Title
    for sel in ["h1", ".recipe-title", ".wprm-recipe-name", "[class*='recipe-title']"]:
        el = soup.select_one(sel)
        if el and el.get_text(strip=True):
            result["title"] = clean_text(el.get_text())
            break

    # Description
    for sel in [".wprm-recipe-summary", ".recipe-summary", "[itemprop='description']"]:
        el = soup.select_one(sel)
        if el and len(el.get_text(strip=True)) > 30:
            result["description"] = clean_text(el.get_text())[:800]
            break

    # Ingredients — try many selectors
    ingredients = []
    for sel in [
        ".wprm-recipe-ingredient",
        "[itemprop='recipeIngredient']",
        ".recipe-ingred_txt",
        ".ingredients li",
        "[class*='Ingredient'] li",
        "[class*='ingredient'] li",
    ]:
        items = soup.select(sel)
        if items and len(items) > 2:
            ingredients = [clean_text(i.get_text()) for i in items if i.get_text(strip=True)]
            break

    # Heading-based fallback
    if not ingredients:
        for h in soup.find_all(["h2", "h3", "h4"]):
            if "ingredient" in h.get_text().lower():
                ul = h.find_next(["ul", "ol"])
                if ul:
                    ingredients = [clean_text(li.get_text()) for li in ul.find_all("li")]
                    break

    result["ingredients"] = ingredients

    # Instructions
    instructions = []
    for sel in [
        ".wprm-recipe-instruction-text",
        "[itemprop='recipeInstructions'] li",
        ".recipe-directions__list--item",
        ".steps li",
        ".instructions li",
        "[class*='direction'] li",
        "[class*='Instruction'] li",
    ]:
        items = soup.select(sel)
        if items and len(items) > 1:
            instructions = [clean_text(i.get_text()) for i in items if i.get_text(strip=True)]
            break

    if not instructions:
        for h in soup.find_all(["h2", "h3", "h4"]):
            if any(w in h.get_text().lower() for w in ["instruction", "direction", "method", "step"]):
                ol = h.find_next("ol")
                if ol:
                    instructions = [clean_text(li.get_text()) for li in ol.find_all("li")]
                    break

    result["instructions"] = instructions
    result["tips"] = []

    return result


def scrape_recipe(meta):
    """Scrape a recipe. Uses manual data if provided, otherwise scrapes."""
    # Use manual data for blocked sites
    if meta.get("manual"):
        print(f"  📝 Using manual data for: {meta['id']}")
        data = meta["manual"].copy()
        data.update({
            "id": meta["id"],
            "url": meta["url"],
            "source": meta["source"],
            "personal_notes": meta.get("personal_notes"),
            "baker": "Vince",
        })
        return data

    print(f"  🌐 Fetching: {meta['id']} ({meta['source']})")
    html = fetch_page(meta["url"])
    if not html:
        return None

    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["nav", "footer", "script", "style", "aside"]):
        tag.decompose()

    # Try JSON-LD first (re-parse with fresh soup before stripping scripts)
    full_soup = BeautifulSoup(html, "lxml")
    data = extract_jsonld_recipe(full_soup)

    if not data or (not data.get("ingredients") and not data.get("instructions")):
        print(f"  ⚠️  JSON-LD empty/missing, trying CSS fallback...")
        data = extract_css_fallback(soup)

    # Fallback title from og:title
    if not data.get("title"):
        meta_el = full_soup.find("meta", property="og:title")
        if meta_el:
            data["title"] = clean_text(meta_el.get("content", ""))

    data.update({
        "id": meta["id"],
        "url": meta["url"],
        "source": meta["source"],
        "personal_notes": meta.get("personal_notes"),
        "baker": "Vince",
    })

    return data


def main():
    scraped, failed = [], []
    print(f"🥐 Scraping {len(RECIPES)} recipes...\n")

    for i, meta in enumerate(RECIPES):
        print(f"[{i+1}/{len(RECIPES)}] {meta['id']}")
        data = scrape_recipe(meta)

        if data:
            out_path = OUTPUT_DIR / f"{meta['id']}.json"
            with open(out_path, "w") as f:
                json.dump(data, f, indent=2)

            ing_count = len(data.get("ingredients", []))
            step_count = len(data.get("instructions", []))
            title = data.get("title", "Unknown")
            print(f"  ✅ '{title}' — {ing_count} ingredients, {step_count} steps")
            scraped.append(meta["id"])
        else:
            failed.append(meta["id"])
            print(f"  ❌ Failed to scrape")

        if not meta.get("manual"):
            time.sleep(1)

    print(f"\n{'='*50}")
    print(f"✅ Scraped: {len(scraped)}/{len(RECIPES)}")
    if failed:
        print(f"❌ Failed: {failed}")

    summary = {"scraped": scraped, "failed": failed, "total": len(RECIPES)}
    with open(OUTPUT_DIR / "_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    print(f"\nData saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
