"""Validation of AI output before it reaches the database or the screen.

Every rule here maps to a product requirement: schema shape, meal and snack
counts, workout frequency, allergens and exclusions, calorie and macro
plausibility, and unsafe recommendations.
"""
from django.conf import settings

MAIN_SLOTS = ("breakfast", "lunch", "dinner")
SNACK_SLOT = "snack"

ALLERGEN_SYNONYMS = {
    "nuts": ["nut", "almond", "cashew", "walnut", "pistachio", "hazelnut", "pecan", "peanut", "macadamia"],
    "nut": ["nut", "almond", "cashew", "walnut", "pistachio", "hazelnut", "pecan", "peanut", "macadamia"],
    "peanut": ["peanut", "groundnut"],
    "peanuts": ["peanut", "groundnut"],
    "dairy": ["milk", "cheese", "yogurt", "yoghurt", "butter", "cream", "whey", "ghee", "labneh"],
    "lactose": ["milk", "cheese", "yogurt", "yoghurt", "butter", "cream", "whey", "ghee", "labneh"],
    "milk": ["milk", "cheese", "yogurt", "yoghurt", "butter", "cream", "whey", "ghee", "labneh"],
    "egg": ["egg", "omelette", "mayonnaise"],
    "eggs": ["egg", "omelette", "mayonnaise"],
    "fish": ["fish", "salmon", "tuna", "cod", "sardine", "mackerel", "tilapia", "anchovy"],
    "seafood": ["fish", "salmon", "tuna", "cod", "sardine", "shrimp", "prawn", "crab", "lobster", "mussel", "squid"],
    "shellfish": ["shrimp", "prawn", "crab", "lobster", "mussel", "oyster", "squid", "scallop"],
    "gluten": ["wheat", "bread", "pasta", "couscous", "barley", "rye", "flour", "semolina", "bulgur", "toast"],
    "wheat": ["wheat", "bread", "pasta", "couscous", "flour", "semolina", "bulgur", "toast"],
    "soy": ["soy", "tofu", "edamame", "tempeh"],
    "soya": ["soy", "tofu", "edamame", "tempeh"],
    "sesame": ["sesame", "tahini"],
    "mustard": ["mustard"],
    "pork": ["pork", "bacon", "ham", "chorizo", "prosciutto"],
    "alcohol": ["wine", "beer", "alcohol"],
}

VEGAN_BANNED = [
    "chicken", "beef", "lamb", "mutton", "pork", "turkey", "duck", "bacon", "ham", "sausage",
    "fish", "salmon", "tuna", "cod", "sardine", "shrimp", "prawn", "crab", "lobster", "anchovy",
    "egg", "milk", "cheese", "yogurt", "yoghurt", "butter", "cream", "whey", "ghee", "honey",
    "gelatin", "mayonnaise",
]
VEGETARIAN_BANNED = [
    "chicken", "beef", "lamb", "mutton", "pork", "turkey", "duck", "bacon", "ham", "sausage",
    "fish", "salmon", "tuna", "cod", "sardine", "shrimp", "prawn", "crab", "lobster", "anchovy",
    "gelatin",
]
PESCATARIAN_BANNED = [
    "chicken", "beef", "lamb", "mutton", "pork", "turkey", "duck", "bacon", "ham", "sausage", "gelatin",
]
HALAL_BANNED = ["pork", "bacon", "ham", "chorizo", "prosciutto", "gelatin", "wine", "beer"]
GLUTEN_FREE_BANNED = ["wheat", "bread", "pasta", "couscous", "barley", "rye", "flour", "semolina", "bulgur", "toast"]
LACTOSE_FREE_BANNED = ["milk", "cheese", "yogurt", "yoghurt", "butter", "cream", "whey", "ghee", "labneh"]

DIET_RULES = {
    "vegan": VEGAN_BANNED,
    "vegetarian": VEGETARIAN_BANNED,
    "pescatarian": PESCATARIAN_BANNED,
    "halal": HALAL_BANNED,
    "gluten_free": GLUTEN_FREE_BANNED,
    "lactose_free": LACTOSE_FREE_BANNED,
}


def _norm(value):
    return " ".join(str(value or "").lower().replace("-", " ").split())


def banned_tokens(context):
    """Build the list of words that must not appear in a meal name or item."""
    tokens = set()
    for raw in list(context.allergies) + list(context.dislikes):
        for piece in str(raw).replace(";", ",").split(","):
            word = _norm(piece)
            if not word:
                continue
            for part in word.split(" and "):
                part = part.strip()
                if len(part) < 3:
                    continue
                if part.endswith("s") and part[:-1] in ALLERGEN_SYNONYMS:
                    part = part[:-1]
                tokens.add(part)
                tokens.update(ALLERGEN_SYNONYMS.get(part, []))
    for word in DIET_RULES.get(context.dietary_pattern, []):
        tokens.add(word)
    return {token for token in tokens if len(token) >= 3}


def contains_banned(text, tokens):
    haystack = f" {_norm(text)} "
    for token in tokens:
        if f" {token} " in haystack or f" {token}s " in haystack:
            return token
    return None


def meal_text(meal):
    parts = [meal.get("name", ""), meal.get("notes", "")]
    for item in meal.get("items") or []:
        if isinstance(item, dict):
            parts.append(str(item.get("name", "")))
        else:
            parts.append(str(item))
    return " ".join(parts)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _num(value, default=0.0):
    if _is_number(value):
        return float(value)
    try:
        return float(str(value).replace("g", "").strip())
    except (TypeError, ValueError):
        return default


def validate_macros(meal, label, errors):
    calories = _num(meal.get("calories"))
    protein = _num(meal.get("protein_g"))
    carbs = _num(meal.get("carbs_g"))
    fat = _num(meal.get("fat_g"))
    if not (50 <= calories <= 2500):
        errors.append(f"{label}: calories must be a number between 50 and 2500.")
    if min(protein, carbs, fat) < 0 or max(protein, carbs, fat) > 500:
        errors.append(f"{label}: macros are out of a plausible range.")
    derived = protein * 4 + carbs * 4 + fat * 9
    if calories > 0 and abs(derived - calories) > max(80, calories * 0.3):
        errors.append(
            f"{label}: macros ({derived:.0f} kcal from protein, carbs, fat) do not match "
            f"the stated {calories:.0f} kcal."
        )


def validate_meal(meal, context, expected_slot=None, errors=None):
    errors = errors if errors is not None else []
    if not isinstance(meal, dict):
        errors.append("A meal entry is not an object.")
        return errors
    slot = _norm(meal.get("slot"))
    name = str(meal.get("name") or "").strip()
    if expected_slot and slot != expected_slot:
        errors.append(f"Meal slot '{slot}' does not match the required slot '{expected_slot}'.")
    if slot not in MAIN_SLOTS + (SNACK_SLOT,):
        errors.append(f"Unknown meal slot '{slot}'.")
    if not name:
        errors.append("A meal has no name.")
    if len(name) > 160:
        errors.append("A meal name is too long.")
    items = meal.get("items")
    if not isinstance(items, list) or not items:
        errors.append(f"Meal '{name}' has no ingredients.")
    validate_macros(meal, f"Meal '{name}'", errors)
    banned = banned_tokens(context)
    hit = contains_banned(meal_text(meal), banned)
    if hit:
        errors.append(f"Meal '{name}' includes an excluded or allergenic ingredient ('{hit}').")
    return errors


def validate_week(data, context):
    """Return a list of error strings. Empty list means the plan is acceptable."""
    errors = []
    if not isinstance(data, dict):
        return ["The AI response is not a JSON object."]
    days = data.get("days")
    if not isinstance(days, list) or len(days) != 7:
        return ["The plan must contain exactly 7 days."]

    numbers = []
    for day in days:
        if not isinstance(day, dict):
            errors.append("A day entry is not an object.")
            continue
        try:
            numbers.append(int(day.get("day")))
        except (TypeError, ValueError):
            errors.append("A day entry has no numeric day index.")
    if sorted(numbers) != list(range(1, 8)):
        errors.append("The plan days must be numbered 1 to 7 without duplicates.")

    training_days = set(context.training_days)
    rest_days = set()
    for day in days:
        if not isinstance(day, dict):
            continue
        try:
            index = int(day.get("day"))
        except (TypeError, ValueError):
            continue
        _validate_day_meals(day, context, index, errors)
        workout = day.get("workout")
        if not isinstance(workout, dict):
            errors.append(f"Day {index} has no workout entry.")
            continue
        if bool(workout.get("is_rest")):
            rest_days.add(index)
            continue
        _validate_workout(workout, index, context, errors)

    workout_days = set(range(1, 8)) - rest_days
    if workout_days != training_days:
        errors.append(
            f"Workout days {sorted(workout_days)} do not match the selected training days "
            f"{sorted(training_days)}."
        )

    shopping = data.get("shopping_list")
    if not isinstance(shopping, list) or not shopping:
        errors.append("The plan has no shopping list.")
    return errors


def _validate_day_meals(day, context, index, errors):
    meals = day.get("meals")
    if not isinstance(meals, list):
        errors.append(f"Day {index} has no meals list.")
        return
    slots = [_norm(meal.get("slot")) for meal in meals if isinstance(meal, dict)]
    main_slots = [slot for slot in slots if slot in MAIN_SLOTS]
    snacks = [slot for slot in slots if slot == SNACK_SLOT]
    if sorted(main_slots) != sorted(context.meal_slots):
        errors.append(
            f"Day {index} must include exactly these meals: {', '.join(context.meal_slots)}."
        )
    if len(snacks) != context.snacks_per_day:
        errors.append(
            f"Day {index} has {len(snacks)} snacks but {context.snacks_per_day} were selected."
        )
    if len(slots) != len(context.meal_slots) + context.snacks_per_day:
        errors.append(f"Day {index} has an unexpected number of meals.")
    for meal in meals:
        validate_meal(meal, context, errors=errors)

    total = sum(_num(meal.get("calories")) for meal in meals if isinstance(meal, dict))
    target = context.calorie_target or 0
    if total < settings.MIN_DAILY_CALORIES:
        errors.append(f"Day {index} totals {total:.0f} kcal, which is below a safe minimum.")
    elif total > settings.MAX_DAILY_CALORIES:
        errors.append(f"Day {index} totals {total:.0f} kcal, which is above a safe maximum.")
    elif target:
        tolerance = settings.PLAN_CALORIE_TOLERANCE + 0.05
        if abs(total - target) / target > tolerance:
            errors.append(
                f"Day {index} totals {total:.0f} kcal but the target is {target} kcal "
                f"(allowed difference {int(tolerance * 100)}%)."
            )


def _validate_workout(workout, index, context, errors):
    exercises = workout.get("exercises")
    if not isinstance(exercises, list) or not exercises:
        errors.append(f"Day {index} is a training day but has no exercises.")
        return
    duration = _num(workout.get("duration_minutes"))
    if duration <= 0 or duration > 120:
        errors.append(f"Day {index} workout duration must be between 1 and 120 minutes.")
    if context.duration_minutes and duration and abs(duration - context.duration_minutes) > 20:
        errors.append(
            f"Day {index} workout lasts {duration:.0f} minutes but the user chose "
            f"{context.duration_minutes} minutes."
        )
    for exercise in exercises:
        if not isinstance(exercise, dict):
            errors.append(f"Day {index} has an invalid exercise entry.")
            continue
        name = str(exercise.get("name") or "").strip()
        if not name:
            errors.append(f"Day {index} has an exercise with no name.")
        sets = _num(exercise.get("sets"), 0)
        if sets > 10:
            errors.append(f"Exercise '{name}' has too many sets ({sets:.0f}).")
        rest = _num(exercise.get("rest_seconds"), 0)
        if rest > 300:
            errors.append(f"Exercise '{name}' has an unsafe rest period.")
        if not str(exercise.get("instructions") or "").strip():
            errors.append(f"Exercise '{name}' has no safe instructions.")


def validate_day(day, context, expected_index):
    """Validate one generated day against the same rules."""
    errors = []
    if not isinstance(day, dict):
        return ["The AI response is not a JSON object."]
    _validate_day_meals(day, context, expected_index, errors)
    workout = day.get("workout")
    if not isinstance(workout, dict):
        errors.append("The day has no workout entry.")
    elif bool(workout.get("is_rest")):
        if expected_index in context.training_days:
            errors.append("This day is a selected training day but was returned as a rest day.")
    elif expected_index not in context.training_days:
        errors.append("This day is not a selected training day but has a workout.")
    else:
        _validate_workout(workout, expected_index, context, errors)
    return errors


def validate_meal_replacement(meal, context, expected_slot, reference_calories):
    errors = validate_meal(meal, context, errors=[], expected_slot=expected_slot)
    calories = _num(meal.get("calories"))
    if reference_calories and calories:
        if abs(calories - reference_calories) / reference_calories > 0.25:
            errors.append(
                f"The replacement has {calories:.0f} kcal but the meal it replaces has "
                f"{reference_calories} kcal. The values must be within 25%."
            )
    return errors
