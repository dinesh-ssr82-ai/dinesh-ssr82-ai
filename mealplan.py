# This cell writes a complete Streamlit app to a file and returns a download link.
# The app implements a Weekly Meal Planner with BMI, RDI, conditions,
# preferences, allergies, home ingredients, and a 7-day plan generator.

from pathlib import Path

app_code = r'''
# Weekly Meal Planner – Streamlit App
# -------------------------------------------------------------
# Features
# 1) Calculates BMI and gives recommended daily calorie intake (Mifflin–St Jeor)
# 2) Collects conditions (Diabetes, Hypertension, Heart, Kidney) and adapts recipes
# 3) Collects culinary & meal preferences + allergies
# 4) Accepts ingredients available at home to prioritize waste reduction
# 5) Generates a 7-day meal plan (Breakfast/Lunch/Dinner/Snack) accordingly
#
# Notes
# - This is a simplified, educational tool. Not medical advice.
# - Recipe tags/constraints are best-effort and illustrative.
# - Extend the recipe database to suit your region & tastes.
# -------------------------------------------------------------

import streamlit as st
import pandas as pd
from dataclasses import dataclass, field
from typing import List, Dict, Tuple
import math
import json
from collections import Counter, defaultdict
import itertools
import random

# -----------------------------
# Page Config
# -----------------------------
st.set_page_config(page_title="Weekly Meal Planner", layout="wide")
st.title("🍽️ Weekly Meal Planner")
st.caption("Personalized meal planning with BMI & health considerations (demo app). Not medical advice.")

# -----------------------------
# Data Structures
# -----------------------------
@dataclass
class Recipe:
    name: str
    meal_type: str  # 'breakfast' | 'lunch' | 'dinner' | 'snack'
    cuisines: List[str]
    veg: bool
    calories: int
    tags: List[str]  # e.g., ["diabetes_friendly","low_sodium","heart_healthy","kidney_friendly"]
    allergens: List[str]  # e.g., ["gluten","nuts","dairy","egg","soy","shellfish"]
    ingredients: List[str]

# -----------------------------
# Sample Recipe Database
# (You can expand/modify these. Try to have at least ~8 per meal type.)
# -----------------------------

RECIPES: List[Recipe] = [
    # --- Breakfast ---
    Recipe("Oats Upma", "breakfast", ["Indian"], True, 320, ["diabetes_friendly","heart_healthy"], [], ["oats","carrot","peas","onion","mustard","curry leaves"]),
    Recipe("Vegetable Poha", "breakfast", ["Indian"], True, 300, ["diabetes_friendly","heart_healthy"], ["nuts"], ["poha","peanut","onion","mustard","curry leaves","turmeric"]),
    Recipe("Moong Dal Chilla", "breakfast", ["Indian"], True, 280, ["diabetes_friendly","heart_healthy","kidney_friendly"], [], ["moong dal","onion","coriander","spices"]),
    Recipe("Ragi Porridge", "breakfast", ["Indian"], True, 290, ["diabetes_friendly","heart_healthy"], ["dairy"], ["ragi","milk","jaggery","cardamom"]),
    Recipe("Greek Yogurt Parfait", "breakfast", ["Global"], True, 350, ["heart_healthy"], ["dairy","nuts"], ["yogurt","oats","berries","nuts"]),
    Recipe("Tofu Scramble Wrap", "breakfast", ["Global"], True, 330, ["diabetes_friendly","heart_healthy"], ["soy","gluten"], ["tofu","capsicum","onion","whole-wheat wrap"]),
    Recipe("Idli with Coconut Chutney", "breakfast", ["South Indian"], True, 310, ["diabetes_friendly","heart_healthy"], ["nuts"], ["idli","coconut","chili","ginger"]),
    Recipe("Egg White Omelette + Toast", "breakfast", ["Global"], False, 320, ["heart_healthy","kidney_friendly"], ["egg","gluten"], ["egg white","spinach","onion","whole-wheat bread"]),

    # --- Lunch ---
    Recipe("Grilled Chicken + Quinoa Salad", "lunch", ["Global"], False, 520, ["diabetes_friendly","heart_healthy","low_sodium"], [], ["chicken","quinoa","lettuce","olive oil","lemon"]),
    Recipe("Chickpea Salad Bowl", "lunch", ["Global"], True, 480, ["diabetes_friendly","heart_healthy","low_sodium"], [], ["chickpea","cucumber","tomato","olive oil","lemon"]),
    Recipe("Millet Khichdi + Salad", "lunch", ["Indian"], True, 500, ["diabetes_friendly","heart_healthy","low_sodium"], [], ["millet","moong dal","carrot","beans"]),
    Recipe("Fish Curry + Brown Rice", "lunch", ["Indian"], False, 560, ["heart_healthy","low_sodium"], ["shellfish"], ["fish","tomato","spices","brown rice"]),
    Recipe("Tofu Stir-fry + Brown Rice", "lunch", ["Asian"], True, 520, ["diabetes_friendly","heart_healthy","low_sodium"], ["soy"], ["tofu","broccoli","carrot","brown rice"]),
    Recipe("Lentil Soup + Roti", "lunch", ["Indian"], True, 510, ["diabetes_friendly","heart_healthy","low_sodium"], ["gluten"], ["masoor dal","onion","tomato","roti"]),
    Recipe("Paneer Tikka Salad", "lunch", ["Indian"], True, 540, ["diabetes_friendly","heart_healthy","low_sodium"], ["dairy"], ["paneer","capsicum","lettuce","yogurt"]),
    Recipe("Veg Quinoa Pulao", "lunch", ["Indian"], True, 500, ["diabetes_friendly","heart_healthy","low_sodium","kidney_friendly"], [], ["quinoa","carrot","beans","peas","spices"]),
    Recipe("Grilled Fish + Veg", "lunch", ["Global"], False, 520, ["heart_healthy","low_sodium","kidney_friendly"], [], ["fish","zucchini","carrot","olive oil","lemon"]),
    Recipe("Sprouted Moong Salad", "lunch", ["Indian"], True, 460, ["diabetes_friendly","heart_healthy","low_sodium"], [], ["sprouts","cucumber","tomato","lemon","spices"]),

    # --- Dinner ---
    Recipe("Moong Dal Khichdi (Low Sodium)", "dinner", ["Indian"], True, 480, ["diabetes_friendly","heart_healthy","low_sodium","kidney_friendly"], [], ["moong dal","rice","cumin","ghee"]),
    Recipe("Grilled Paneer + Veg", "dinner", ["Indian"], True, 520, ["diabetes_friendly","heart_healthy","low_sodium"], ["dairy"], ["paneer","bell pepper","onion","spices"]),
    Recipe("Vegetable Quinoa Stir-fry", "dinner", ["Global"], True, 500, ["diabetes_friendly","heart_healthy","low_sodium","kidney_friendly"], [], ["quinoa","broccoli","carrot","olive oil"]),
    Recipe("Tandoori Chicken + Salad", "dinner", ["Indian"], False, 540, ["heart_healthy","low_sodium"], [], ["chicken","yogurt","spices","lettuce"]),
    Recipe("Grilled Fish Tacos (Whole-wheat)", "dinner", ["Global"], False, 560, ["heart_healthy","low_sodium"], ["gluten"], ["fish","whole-wheat tortilla","lettuce","yogurt"]),
    Recipe("Chana Masala + Roti", "dinner", ["Indian"], True, 520, ["diabetes_friendly","heart_healthy","low_sodium"], ["gluten"], ["chickpea","tomato","onion","roti"]),
    Recipe("Mushroom & Peas Curry + Rice", "dinner", ["Indian"], True, 510, ["diabetes_friendly","heart_healthy","low_sodium","kidney_friendly"], [], ["mushroom","peas","onion","rice"]),
    Recipe("Tofu & Veg Rice Bowl", "dinner", ["Asian"], True, 510, ["diabetes_friendly","heart_healthy","low_sodium"], ["soy"], ["tofu","carrot","beans","rice"]),

    # --- Snacks ---
    Recipe("Roasted Chana", "snack", ["Indian"], True, 180, ["diabetes_friendly","heart_healthy","low_sodium","kidney_friendly"], [], ["chana","spices"]),
    Recipe("Carrot & Cucumber Sticks + Hummus", "snack", ["Global"], True, 220, ["diabetes_friendly","heart_healthy","low_sodium"], [], ["carrot","cucumber","chickpea","tahini","lemon"]),
    Recipe("Buttermilk (Chaas)", "snack", ["Indian"], True, 120, ["heart_healthy","low_sodium","kidney_friendly"], ["dairy"], ["yogurt","water","spices"]),
    Recipe("Apple Slices + Peanut Butter", "snack", ["Global"], True, 220, ["diabetes_friendly","heart_healthy"], ["nuts"], ["apple","peanut butter"]),
    Recipe("Boiled Egg Whites", "snack", ["Global"], False, 110, ["heart_healthy","low_sodium","kidney_friendly"], ["egg"], ["egg white","salt","pepper"]),
    Recipe("Paneer Cubes + Mint", "snack", ["Indian"], True, 190, ["diabetes_friendly","heart_healthy","low_sodium"], ["dairy"], ["paneer","mint","lemon"]),
    Recipe("Sprouts Chaat (Low Salt)", "snack", ["Indian"], True, 200, ["diabetes_friendly","heart_healthy","low_sodium"], [], ["sprouts","onion","tomato","lemon"]),
    Recipe("Yogurt + Berries", "snack", ["Global"], True, 160, ["heart_healthy","low_sodium"], ["dairy"], ["yogurt","berries"]),
]

# Map disease -> required tags
DISEASE_TAGS = {
    "Diabetes": "diabetes_friendly",
    "Hypertension": "low_sodium",
    "Heart disease": "heart_healthy",
    "Kidney disease": "kidney_friendly",
}

ALL_ALLERGENS = ["gluten","nuts","dairy","egg","soy","shellfish"]
ALL_CUISINES = sorted({c for r in RECIPES for c in r.cuisines})
MEAL_TYPES = ["breakfast","lunch","dinner","snack"]
DAYS = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]

# -----------------------------
# Helpers
# -----------------------------
def calc_bmi(weight_kg: float, height_cm: float) -> Tuple[float, str]:
    if height_cm <= 0 or weight_kg <= 0:
        return 0.0, "Invalid"
    h_m = height_cm / 100
    bmi = weight_kg / (h_m*h_m)
    if bmi < 18.5:
        cat = "Underweight"
    elif bmi < 25:
        cat = "Normal"
    elif bmi < 30:
        cat = "Overweight"
    else:
        cat = "Obese"
    return round(bmi, 1), cat

def mifflin_st_jeor(sex: str, age: int, height_cm: float, weight_kg: float) -> float:
    # BMR
    if sex.lower().startswith("m"):
        bmr = 10*weight_kg + 6.25*height_cm - 5*age + 5
    else:
        bmr = 10*weight_kg + 6.25*height_cm - 5*age - 161
    return bmr

def recommended_calories(sex: str, age: int, height_cm: float, weight_kg: float, activity: str) -> int:
    bmr = mifflin_st_jeor(sex, age, height_cm, weight_kg)
    factors = {
        "Sedentary (little or no exercise)": 1.2,
        "Lightly active (1–3 days/wk)": 1.375,
        "Moderately active (3–5 days/wk)": 1.55,
        "Very active (6–7 days/wk)": 1.725,
        "Super active (physical job, athlete)": 1.9,
    }
    tdee = bmr * factors.get(activity, 1.2)
    return int(round(tdee))

def normalize_words(text: str) -> List[str]:
    return [w.strip().lower() for w in text.replace("\n"," ").split(",") if w.strip()]

def has_any(item_list: List[str], words: List[str]) -> bool:
    s = set(w.lower() for w in item_list)
    for w in words:
        if w.lower() in s:
            return True
    return False

def satisfies_diseases(recipe: Recipe, diseases: List[str]) -> bool:
    for d in diseases:
        tag = DISEASE_TAGS.get(d)
        if tag and tag not in recipe.tags:
            return False
    return True

def satisfies_allergies(recipe: Recipe, allergies: List[str]) -> bool:
    for a in allergies:
        if a in recipe.allergens:
            return False
    return True

def satisfies_preferences(recipe: Recipe, veg_only: bool, cuisines: List[str]) -> bool:
    if veg_only and not recipe.veg:
        return False
    if cuisines:
        # require at least one cuisine match
        if set(cuisines).isdisjoint(set(recipe.cuisines)):
            return False
    return True

def satisfies_exclusions(recipe: Recipe, exclude_words: List[str]) -> bool:
    if not exclude_words:
        return True
    text = " ".join(recipe.ingredients + [recipe.name] + recipe.cuisines).lower()
    return not any(w.lower() in text for w in exclude_words)

def recipe_score(recipe: Recipe, available_ings: List[str], cuisines_pref: List[str], meal_type: str) -> int:
    score = 0
    # Prefer recipes that use available ingredients (reduce waste)
    avail_set = set(a.lower() for a in available_ings)
    used = sum(1 for ing in recipe.ingredients if ing.lower() in avail_set)
    score += used * 2

    # Prefer matching cuisines
    score += len(set(cuisines_pref).intersection(set(recipe.cuisines)))

    # Slight bias for correct meal type (should always match though)
    score += 1 if recipe.meal_type == meal_type else 0
    return score

def filter_candidates(meal_type: str, diseases: List[str], allergies: List[str], veg_only: bool,
                      cuisines: List[str], exclude_words: List[str]) -> List[Recipe]:
    cand = [r for r in RECIPES if r.meal_type == meal_type]
    cand = [r for r in cand if satisfies_diseases(r, diseases)]
    cand = [r for r in cand if satisfies_allergies(r, allergies)]
    cand = [r for r in cand if satisfies_preferences(r, veg_only, cuisines)]
    cand = [r for r in cand if satisfies_exclusions(r, exclude_words)]
    return cand

def choose_recipe_for_slot(meal_type: str, target_cals: int, candidates: List[Recipe],
                           available_ings: List[str], cuisines_pref: List[str],
                           used_counts: Dict[str,int], max_repeats: int) -> Recipe | None:
    if not candidates:
        return None

    # Score by waste reduction + cuisine + closeness to target
    scored = []
    for r in candidates:
        score = recipe_score(r, available_ings, cuisines_pref, meal_type)
        # Penalize if over target by a lot
        cal_diff = abs(r.calories - target_cals)
        # Convert to a subtractive factor (smaller diff -> higher score)
        score2 = score - (cal_diff / 100.0)
        # Penalize repeats
        repeat_penalty = used_counts.get(r.name, 0) * 1.5
        score2 -= repeat_penalty
        scored.append((score2, r))

    scored.sort(key=lambda x: x[0], reverse=True)

    # pick first that respects max_repeats
    for _, r in scored:
        if used_counts.get(r.name, 0) < max_repeats:
            return r
    # If all exceeded, allow the top one
    return scored[0][1] if scored else None

def generate_week_plan(
    diseases: List[str],
    allergies: List[str],
    veg_only: bool,
    cuisines_pref: List[str],
    exclude_words: List[str],
    available_ings: List[str],
    daily_cal_target: int,
    meal_share: Dict[str,float] = None,
    max_repeats: int = 1
):
    if meal_share is None:
        meal_share = {"breakfast":0.25,"lunch":0.30,"dinner":0.30,"snack":0.15}

    plan_rows = []
    used_counts = defaultdict(int)

    for day in DAYS:
        for meal in MEAL_TYPES:
            candidates = filter_candidates(meal, diseases, allergies, veg_only, cuisines_pref, exclude_words)
            if not candidates:
                plan_rows.append({
                    "Day": day, "Meal": meal, "Recipe": "No suitable recipe found",
                    "Calories": 0, "Key ingredients": ""
                })
                continue

            target_cals = int(round(daily_cal_target * meal_share.get(meal, 0.25)))
            chosen = choose_recipe_for_slot(meal, target_cals, candidates, available_ings, cuisines_pref, used_counts, max_repeats)
            if chosen is None:
                plan_rows.append({
                    "Day": day, "Meal": meal, "Recipe": "No suitable recipe found",
                    "Calories": 0, "Key ingredients": ""
                })
            else:
                used_counts[chosen.name] += 1
                plan_rows.append({
                    "Day": day,
                    "Meal": meal.capitalize(),
                    "Recipe": chosen.name,
                    "Calories": chosen.calories,
                    "Key ingredients": ", ".join(chosen.ingredients[:5])
                })

    df = pd.DataFrame(plan_rows)
    # Aggregate total/day
    totals = df.groupby("Day")["Calories"].sum().reindex(DAYS)
    return df, totals

def build_shopping_list(plan_df: pd.DataFrame, available_ings: List[str]) -> List[Tuple[str,int]]:
    # map recipe name -> ingredients
    name_to_ingredients = {r.name: r.ingredients for r in RECIPES}
    needed = []
    for _, row in plan_df.iterrows():
        recipe = row["Recipe"]
        if recipe in name_to_ingredients:
            needed.extend(name_to_ingredients[recipe])
    counts = Counter([i.lower() for i in needed])
    for a in available_ings:
        al = a.lower()
        if al in counts:
            del counts[al]
    items = sorted(counts.items(), key=lambda x: (-x[1], x[0]))
    return items

# -----------------------------
# Sidebar Inputs
# -----------------------------
with st.sidebar:
    st.header("👤 Personal Details")
    col1, col2 = st.columns(2)
    with col1:
        age = st.number_input("Age (years)", min_value=10, max_value=100, value=30, step=1)
        height_cm = st.number_input("Height (cm)", min_value=120.0, max_value=220.0, value=170.0, step=0.5)
    with col2:
        weight_kg = st.number_input("Weight (kg)", min_value=30.0, max_value=200.0, value=70.0, step=0.5)
        sex = st.selectbox("Sex", ["Male","Female","Other"], index=0)

    activity = st.selectbox(
        "Activity Level",
        ["Sedentary (little or no exercise)",
         "Lightly active (1–3 days/wk)",
         "Moderately active (3–5 days/wk)",
         "Very active (6–7 days/wk)",
         "Super active (physical job, athlete)"],
        index=1
    )

    st.divider()
    st.header("🩺 Health Conditions")
    conditions = st.multiselect("Select any that apply:", ["Diabetes","Hypertension","Heart disease","Kidney disease"])

    st.divider()
    st.header("🍽️ Preferences")
    veg_only = st.checkbox("Vegetarian only", value=False)
    cuisines_pref = st.multiselect("Preferred cuisines (optional)", ALL_CUISINES, default=[])
    allergies = st.multiselect("Allergies (exclude)", ALL_ALLERGENS, default=[])
    exclude_free = st.text_input("Foods to avoid (comma-separated)", value="")
    exclude_words = normalize_words(exclude_free)

    st.divider()
    st.header("🏠 Ingredients at Home")
    available_text = st.text_area("List ingredients you already have (comma-separated)", height=100, value="oats, onion, tomato, rice, yogurt, carrot, cucumber, lemon, chickpea, chicken, paneer")
    available_ings = normalize_words(available_text)

    st.divider()
    st.header("⚙️ Options")
    st.caption("Meal calorie split: Breakfast 25%, Lunch 30%, Dinner 30%, Snack 15%")
    max_repeats = st.slider("Max repeats per recipe (per week)", min_value=1, max_value=3, value=1, step=1)

# -----------------------------
# BMI & Calorie Guidance
# -----------------------------
bmi, bmi_cat = calc_bmi(weight_kg, height_cm)
calories_target = recommended_calories(sex, age, height_cm, weight_kg, activity)

c1, c2, c3 = st.columns(3)
with c1:
    st.metric("BMI", bmi, help=f"Category: {bmi_cat}")
with c2:
    st.metric("BMI Category", bmi_cat)
with c3:
    st.metric("Recommended Daily Calories", f"{calories_target} kcal", help="Based on Mifflin–St Jeor TDEE")

st.info("**Disclaimer:** This tool provides general guidance and is not a substitute for professional medical advice. Always consult a qualified healthcare provider for personalized recommendations.")

# -----------------------------
# Generate Plan
# -----------------------------
generate = st.button("🔄 Generate Weekly Meal Plan", type="primary")

if generate:
    plan_df, totals = generate_week_plan(
        diseases=conditions,
        allergies=allergies,
        veg_only=veg_only,
        cuisines_pref=cuisines_pref,
        exclude_words=exclude_words,
        available_ings=available_ings,
        daily_cal_target=calories_target,
        max_repeats=max_repeats
    )

    tab1, tab2, tab3 = st.tabs(["📅 Weekly Plan", "🛒 Shopping List", "📚 Recipe Browser"])

    with tab1:
        st.subheader("Your 7-Day Plan")
        st.dataframe(plan_df, use_container_width=True, hide_index=True)
        st.write("**Daily calorie totals (target ~{} kcal):**".format(calories_target))
        totals_df = totals.reset_index().rename(columns={"index":"Day","Calories":"Total Calories"})
        st.dataframe(totals_df, use_container_width=True, hide_index=True)

        # Downloads
        csv_bytes = plan_df.to_csv(index=False).encode("utf-8")
        json_bytes = json.dumps({
            "settings": {
                "age": age, "sex": sex, "height_cm": height_cm, "weight_kg": weight_kg,
                "activity": activity, "conditions": conditions, "veg_only": veg_only,
                "cuisines_pref": cuisines_pref, "allergies": allergies,
                "exclude_words": exclude_words, "available_ingredients": available_ings,
                "daily_calorie_target": calories_target, "max_repeats": max_repeats
            },
            "plan": plan_df.to_dict(orient="records")
        }, indent=2).encode("utf-8")

        st.download_button("⬇️ Download Plan (CSV)", data=csv_bytes, file_name="weekly_meal_plan.csv", mime="text/csv")
        st.download_button("⬇️ Download Plan + Settings (JSON)", data=json_bytes, file_name="weekly_meal_plan.json", mime="application/json")

    with tab2:
        st.subheader("Shopping List (Excludes what you already have)")
        items = build_shopping_list(plan_df, available_ings=available_ings)
        if not items:
            st.success("Looks like you have everything you need! 🎉")
        else:
            shop_df = pd.DataFrame(items, columns=["Item","Count in recipes"]).reset_index(drop=True)
            st.dataframe(shop_df, use_container_width=True, hide_index=True)
            shop_csv = shop_df.to_csv(index=False).encode("utf-8")
            st.download_button("⬇️ Download Shopping List (CSV)", data=shop_csv, file_name="shopping_list.csv", mime="text/csv")

    with tab3:
        st.subheader("Recipe Browser")
        # Filters for browse
        colb1, colb2, colb3 = st.columns(3)
        with colb1:
            b_meal = st.selectbox("Meal Type", ["any"] + MEAL_TYPES, index=0)
        with colb2:
            b_cuisine = st.selectbox("Cuisine", ["any"] + ALL_CUISINES, index=0)
        with colb3:
            b_veg = st.selectbox("Veg/Non-veg", ["any","veg","non-veg"], index=0)

        def browse_filter(r: Recipe) -> bool:
            if b_meal != "any" and r.meal_type != b_meal: return False
            if b_cuisine != "any" and b_cuisine not in r.cuisines: return False
            if b_veg == "veg" and not r.veg: return False
            if b_veg == "non-veg" and r.veg: return False
            return True

        browse_rows = []
        for r in RECIPES:
            if browse_filter(r):
                browse_rows.append({
                    "Name": r.name,
                    "Meal": r.meal_type.capitalize(),
                    "Cuisines": ", ".join(r.cuisines),
                    "Veg": "Yes" if r.veg else "No",
                    "Calories": r.calories,
                    "Tags": ", ".join(r.tags),
                    "Allergens": ", ".join(r.allergens),
                    "Key ingredients": ", ".join(r.ingredients[:6])
                })
        if browse_rows:
            st.dataframe(pd.DataFrame(browse_rows), use_container_width=True, hide_index=True)
        else:
            st.warning("No recipes match the current browse filters.")

else:
    st.caption("Fill the details on the left and click **Generate Weekly Meal Plan**.")
'''



