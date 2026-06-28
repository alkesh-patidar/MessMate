import json
from typing import Dict
from sqlalchemy.orm import Session
from app import models

# Recipe database: ingredient amounts per meal in grams / milliliters
RECIPES = {
    "roti": {"Flour (Atta)": 45, "Oil/Ghee": 5},
    "rice": {"Rice": 65},
    "dal": {"Pulses (Dal)": 35, "Oil/Ghee": 5, "Spices": 2},
    "paneer": {"Paneer": 80, "Dairy (Cream/Milk)": 15, "Tomato": 40, "Oil/Ghee": 5},
    "chicken": {"Chicken": 150, "Onion": 50, "Tomato": 30, "Oil/Ghee": 8, "Spices": 4},
    "aloo": {"Potato (Aloo)": 100, "Oil/Ghee": 5, "Spices": 2},
    "mix veg": {"Vegetables": 120, "Oil/Ghee": 6, "Spices": 2},
    "biryani": {"Rice": 80, "Chicken": 100, "Oil/Ghee": 10, "Spices": 5},
    "egg": {"Eggs (pcs)": 2, "Onion": 30, "Tomato": 20, "Oil/Ghee": 5},
    "salad": {"Vegetables (Cucumber/Tomato)": 50},
    "raita": {"Dairy (Curd)": 60}
}

def predict_ingredients(menu_items: list[str], meal_count: int) -> Dict[str, str]:
    """
    Calculate the required quantities of ingredients for a given list of menu items
    and a predicted headcount. Returns quantities in Kg, Liters, or Pieces.
    """
    if meal_count <= 0:
        return {}

    total_ingredients = {}

    # Basic defaults for oil/salt/spices per head if not covered
    total_ingredients["Oil/Ghee"] = 5 * meal_count  # baseline oil
    total_ingredients["Spices"] = 2 * meal_count    # baseline spices
    total_ingredients["Salt"] = 3 * meal_count      # baseline salt

    matched_any = False
    for item in menu_items:
        item_lower = item.lower()
        # Find which keys in RECIPES are mentioned in the menu item
        for recipe_key, ingredients in RECIPES.items():
            if recipe_key in item_lower:
                matched_any = True
                for ing_name, gram_per_head in ingredients.items():
                    total_ingredients[ing_name] = total_ingredients.get(ing_name, 0) + (gram_per_head * meal_count)

    # If menu items did not match predefined recipes, apply a generic meal estimate
    if not matched_any:
        # Standard generic meal: Roti, Rice, Dal, Sabji
        generic_ingredients = {
            "Flour (Atta)": 40 * meal_count,
            "Rice": 50 * meal_count,
            "Pulses (Dal)": 25 * meal_count,
            "Vegetables": 80 * meal_count,
            "Oil/Ghee": 10 * meal_count,
            "Spices": 3 * meal_count
        }
        for ing_name, grams in generic_ingredients.items():
            total_ingredients[ing_name] = total_ingredients.get(ing_name, 0) + grams

    # Format output (convert grams to kg/liters where appropriate)
    formatted_ingredients = {}
    for ing_name, quantity in total_ingredients.items():
        if "pcs" in ing_name:
            formatted_ingredients[ing_name] = f"{int(quantity)} pcs"
        elif "Oil" in ing_name or "Cream" in ing_name or "Curd" in ing_name:
            # Convert ml to Liters
            liters = quantity / 1000.0
            formatted_ingredients[ing_name] = f"{liters:.2f} L"
        else:
            # Convert grams to Kg
            kg = quantity / 1000.0
            formatted_ingredients[ing_name] = f"{kg:.2f} Kg"

    return formatted_ingredients
