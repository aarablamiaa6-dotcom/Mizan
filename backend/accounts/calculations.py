"""Deterministic fitness and nutrition calculations.

Units: mass in kilograms (kg), height and waist in centimetres (cm), energy in
kilocalories (kcal), intake in grams (g). All arithmetic happens on this
backend; the AI provider never calculates targets.

Formulas
--------
BMI          weight_kg / (height_m ** 2)                       (WHO screening)
BMR          Mifflin-St Jeor (1990):
               male   : 10*w + 6.25*h - 5*age + 5
               female : 10*w + 6.25*h - 5*age - 161
               unspecified: average of the two constants (-78)
TDEE         BMR * activity multiplier
Calories     TDEE * goal factor, clamped to safe floors and caps.

Assumptions and limits
----------------------
* Mifflin-St Jeor is an estimate, not a measurement. It needs a valid height,
  weight, age, and (for best accuracy) sex. It cannot measure body fat.
* BMI is a screening measure only. It does not diagnose anything.
* A safe deficit is at most 20% of TDEE and never more than 500 kcal/day.
  A safe surplus is at most 15% of TDEE and never more than 400 kcal/day.
* Calorie targets never go below the higher of BMR*1.1 and the sex floor
  (1500 kcal male, 1200 kcal female, 1300 kcal unspecified).
* Users who flag a high-risk screening answer never get a restrictive target.
* Every number is approximate. The app never promises a result or a deadline.
"""
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

CALCULATION_VERSION = "1.0"

ACTIVITY_MULTIPLIERS = {
    "sedentary": 1.2,
    "light": 1.375,
    "moderate": 1.55,
    "very_active": 1.725,
}

ACTIVITY_LABELS = {
    "sedentary": "Sedentary",
    "light": "Lightly active",
    "moderate": "Moderately active",
    "very_active": "Very active",
}

GOAL_LABELS = {
    "weight_loss": "Weight loss",
    "weight_gain": "Weight gain",
    "muscle_gain": "Muscle gain",
    "recomposition": "Body recomposition",
    "maintenance": "Weight maintenance",
    "general_fitness": "General fitness",
}

# (factor applied to TDEE, max absolute change kcal/day)
GOAL_CALORIE_FACTORS = {
    "weight_loss": (0.85, 500),
    "weight_gain": (1.12, 400),
    "muscle_gain": (1.10, 350),
    "recomposition": (0.92, 300),
    "maintenance": (1.0, 0),
    "general_fitness": (1.0, 0),
}

CALORIE_FLOOR = {"male": 1500, "female": 1200, "unspecified": 1300}

PROTEIN_PER_KG = {
    "weight_loss": (1.6, 2.2),
    "weight_gain": (1.4, 1.8),
    "muscle_gain": (1.6, 2.0),
    "recomposition": (1.8, 2.2),
    "maintenance": (1.2, 1.8),
    "general_fitness": (1.2, 1.6),
}

# kg per week, used for a range only. Never shown as a guaranteed date.
WEEKLY_RATE = {
    "weight_loss": (0.25, 0.75),
    "weight_gain": (0.2, 0.5),
    "muscle_gain": (0.1, 0.3),
    "recomposition": (0.0, 0.2),
    "maintenance": (-0.2, 0.2),
    "general_fitness": (-0.2, 0.2),
}

INPUT_RANGES = {
    "height_cm": (100, 250),
    "weight_kg": (30, 300),
    "target_weight_kg": (30, 300),
    "waist_cm": (40, 200),
    "age": (13, 100),
    "sleep_hours": (0, 16),
    "session_minutes": (10, 120),
    "snacks_per_day": (0, 3),
    "training_frequency": (0, 7),
}


def _f(value):
    if value is None:
        return None
    if isinstance(value, Decimal):
        return float(value)
    return float(value)


def build_age(date_of_birth):
    """Age in whole years on today's date."""
    if not date_of_birth:
        return None
    today = date.today()
    return today.year - date_of_birth.year - (
        (today.month, today.day) < (date_of_birth.month, date_of_birth.day)
    )


def bmi(weight_kg, height_cm):
    """Return BMI rounded to 1 decimal, or None when inputs are invalid."""
    weight, height = _f(weight_kg), _f(height_cm)
    if not weight or not height or height <= 0:
        return None
    if not (INPUT_RANGES["height_cm"][0] <= height <= INPUT_RANGES["height_cm"][1]):
        return None
    value = weight / ((height / 100) ** 2)
    return round(value, 1)


def bmi_category(value):
    if value is None:
        return ("unknown", "Not enough data for a BMI estimate.")
    if value < 18.5:
        return ("underweight", "Below the standard screening range.")
    if value < 25:
        return ("healthy", "Inside the standard screening range.")
    if value < 30:
        return ("overweight", "Above the standard screening range.")
    return ("obese", "Well above the standard screening range.")


def bmr(weight_kg, height_cm, age, sex="unspecified"):
    """Mifflin-St Jeor BMR in kcal/day. Returns None when inputs are missing."""
    weight, height, years = _f(weight_kg), _f(height_cm), _f(age)
    if not weight or not height or not years:
        return None
    if not (INPUT_RANGES["age"][0] <= years <= INPUT_RANGES["age"][1]):
        return None
    if not (INPUT_RANGES["weight_kg"][0] <= weight <= INPUT_RANGES["weight_kg"][1]):
        return None
    base = 10 * weight + 6.25 * height - 5 * years
    offset = {"male": 5.0, "female": -161.0}.get(sex, -78.0)
    return round(base + offset)


def tdee(bmr_value, activity_level):
    """Total daily energy expenditure. Falls back to the sedentary multiplier."""
    if not bmr_value:
        return None
    multiplier = ACTIVITY_MULTIPLIERS.get(activity_level, ACTIVITY_MULTIPLIERS["sedentary"])
    return round(bmr_value * multiplier)


def calorie_target(tdee_value, goal_type, bmr_value, sex="unspecified", high_risk=False):
    """Return (target, applied_note) with safe limits applied."""
    if not tdee_value:
        return None, "Not enough data to estimate a calorie target."
    if high_risk:
        return tdee_value, (
            "Because of a health answer you gave, no calorie restriction is applied. "
            "A qualified professional should review your plan."
        )
    factor, max_change = GOAL_CALORIE_FACTORS.get(goal_type, (1.0, 0))
    target = tdee_value * factor
    if max_change:
        delta = target - tdee_value
        if abs(delta) > max_change:
            target = tdee_value + (max_change if delta > 0 else -max_change)
    floor = max(CALORIE_FLOOR.get(sex, 1300), (bmr_value or 0) * 1.1)
    note = ""
    if target < floor:
        target = floor
        note = "The target was raised to a safe minimum for your data."
    return round(target), note


def macro_targets(calories, weight_kg, goal_type):
    """Protein, fat, and carbohydrate ranges. Returns dict of gram ranges."""
    weight = _f(weight_kg) or 0
    if not calories or weight <= 0:
        return None
    low_p, high_p = PROTEIN_PER_KG.get(goal_type, (1.2, 1.8))
    protein_min = round(weight * low_p)
    protein_max = round(weight * high_p)
    fat_min = round(calories * 0.25 / 9)
    fat_max = round(calories * 0.33 / 9)
    protein_mid = (protein_min + protein_max) / 2
    fat_mid = (fat_min + fat_max) / 2
    remaining = calories - protein_mid * 4 - fat_mid * 9
    carb_mid = max(remaining / 4, weight * 2.0)
    carb_min = round(max(0.75 * carb_mid, 80))
    carb_max = round(1.25 * carb_mid or 0)
    return {
        "protein_g": {"min": protein_min, "max": protein_max, "target": round(protein_mid)},
        "carbs_g": {"min": carb_min, "max": carb_max, "target": round(carb_mid)},
        "fat_g": {"min": fat_min, "max": fat_max, "target": round(fat_mid)},
    }


def progress_estimate(goal_type, current_weight, target_weight=None, today=None):
    """Return a weekly rate range and a review date. Not a promise."""
    today = today or date.today()
    low, high = WEEKLY_RATE.get(goal_type, (-0.2, 0.2))
    result = {
        "weekly_rate_kg": {"min": low, "max": high},
        "review_date": (today + timedelta(days=28)).isoformat(),
        "weeks_to_target": None,
        "note": (
            "Estimates are approximate ranges based on standard formulas, "
            "not a guaranteed timeline."
        ),
    }
    current, target = _f(current_weight), _f(target_weight)
    if current and target and high > 0:
        difference = abs(target - current)
        if difference < 0.5:
            result["weeks_to_target"] = {"min": 0, "max": 0}
        else:
            faster = difference / high
            slower = difference / low if low > 0 else None
            result["weeks_to_target"] = {
                "min": int(round(faster)),
                "max": int(round(slower)) if slower else None,
            }
    return result


@dataclass
class EstimateSummary:
    available: bool
    version: str = CALCULATION_VERSION
    bmi: float | None = None
    bmi_category: str | None = None
    bmi_note: str = ""
    bmr: int | None = None
    tdee: int | None = None
    activity_level: str | None = None
    calories: int | None = None
    calorie_note: str = ""
    macros: dict = field(default_factory=dict)
    goal_type: str | None = None
    progress: dict = field(default_factory=dict)
    warnings: list = field(default_factory=list)
    missing: list = field(default_factory=list)
    high_risk: bool = False

    def as_dict(self):
        return {
            "available": self.available,
            "version": self.version,
            "bmi": self.bmi,
            "bmi_category": self.bmi_category,
            "bmi_note": self.bmi_note,
            "bmr": self.bmr,
            "tdee": self.tdee,
            "activity_level": self.activity_level,
            "calories": self.calories,
            "calorie_note": self.calorie_note,
            "macros": self.macros,
            "goal_type": self.goal_type,
            "goal_label": GOAL_LABELS.get(self.goal_type or "", None),
            "progress": self.progress,
            "warnings": self.warnings,
            "missing": self.missing,
            "high_risk": self.high_risk,
        }


def build_estimate(profile, goal=None, today=None):
    """Build the full estimate from a Profile and optional active FitnessGoal."""
    goal_type = getattr(goal, "goal_type", None)
    target_weight = getattr(goal, "target_weight_kg", None) or profile.target_weight_kg
    summary = EstimateSummary(available=False, goal_type=goal_type)
    summary.high_risk = profile.is_high_risk
    summary.activity_level = profile.activity_level or None

    missing = []
    if not profile.height_cm:
        missing.append("height_cm")
    if not profile.weight_kg:
        missing.append("weight_kg")
    if not profile.date_of_birth:
        missing.append("date_of_birth")
    if not profile.activity_level:
        missing.append("activity_level")
    summary.missing = missing

    bmi_value = bmi(profile.weight_kg, profile.height_cm)
    if bmi_value is not None:
        category, note = bmi_category(bmi_value)
        summary.bmi = bmi_value
        summary.bmi_category = category
        summary.bmi_note = note + " BMI is a screening measure, not a diagnosis."

    bmr_value = bmr(profile.weight_kg, profile.height_cm, profile.age, profile.sex)
    summary.bmr = bmr_value
    summary.tdee = tdee(bmr_value, profile.activity_level)

    if summary.tdee and goal_type:
        calories, note = calorie_target(
            summary.tdee, goal_type, bmr_value, profile.sex, profile.is_high_risk
        )
        summary.calories = calories
        summary.calorie_note = note
        summary.macros = macro_targets(calories, profile.weight_kg, goal_type) or {}
        summary.progress = progress_estimate(
            goal_type, profile.weight_kg, target_weight, today=today
        )

    if summary.high_risk:
        summary.warnings.append(
            "You reported a health situation that needs professional guidance. "
            "MIZAN does not create restrictive targets in this case. Please talk to a "
            "qualified healthcare professional before you change your diet or training."
        )
    if summary.bmi and summary.bmi >= 30:
        summary.warnings.append(
            "Your BMI is in a high screening range. A healthcare professional can help "
            "you choose a safe plan."
        )
    if profile.age is not None and profile.age < 18:
        summary.warnings.append(
            "MIZAN is built for adults. If you are under 18, ask a professional for guidance."
        )
    if not goal_type:
        summary.missing.append("goal")

    summary.available = bool(summary.tdee and summary.calories)
    return summary


def validate_profile_ranges(data):
    """Return a dict of field -> error for out-of-range numbers."""
    errors = {}
    for field_name, (low, high) in INPUT_RANGES.items():
        if field_name in data and data[field_name] is not None:
            try:
                value = float(data[field_name])
            except (TypeError, ValueError):
                errors[field_name] = "Please enter a number."
                continue
            if not (low <= value <= high):
                errors[field_name] = f"Enter a value between {low} and {high}."
    return errors
