"""Build the minimal AI context from stored user data.

Only the data the provider needs is included. The API key never enters this
module.
"""
from dataclasses import asdict, dataclass, field

from accounts import calculations

DEFAULT_TRAINING_DAYS = [1, 3, 5]


@dataclass
class PlanContext:
    goal_type: str
    goal_label: str
    calorie_target: int | None
    macros: dict
    bmi: float | None
    weight_kg: float | None
    activity_level: str | None
    meal_slots: list
    snacks_per_day: int
    dietary_pattern: str
    allergies: list
    dislikes: list
    favorites: list
    cuisines: list
    budget: str | None
    cooking_minutes: int | None
    cooking_skill: str
    meal_prep: str
    fasting: str
    training_days: list
    location: str
    equipment: list
    experience: str
    duration_minutes: int
    training_types: list
    high_risk: bool
    warnings: list = field(default_factory=list)

    def as_dict(self):
        return asdict(self)

    @property
    def required_slots(self):
        return list(self.meal_slots) + [f"snack_{i + 1}" for i in range(self.snacks_per_day)]

    @property
    def training_day_count(self):
        return len(self.training_days)


def _split(value):
    if not value:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    return [item.strip() for item in str(value).split(",") if item.strip()]


def build_context(user):
    from accounts.services import active_goal, get_nutrition, get_profile, get_training

    profile = get_profile(user)
    nutrition = get_nutrition(user)
    training = get_training(user)
    goal = active_goal(user)
    estimate = calculations.build_estimate(profile, goal)

    goal_type = goal.goal_type if goal else "general_fitness"
    training_days = sorted(training.preferred_days or DEFAULT_TRAINING_DAYS)
    training_days = [day for day in training_days if 1 <= day <= 7][:7]
    if not training_days:
        training_days = DEFAULT_TRAINING_DAYS

    budget = None
    if nutrition.budget_amount:
        budget = f"{nutrition.budget_amount} per {nutrition.budget_period or 'day'}"

    context = PlanContext(
        goal_type=goal_type,
        goal_label=calculations.GOAL_LABELS.get(goal_type, goal_type.replace("_", " ").title()),
        calorie_target=estimate.calories,
        macros=estimate.macros,
        bmi=estimate.bmi,
        weight_kg=float(profile.weight_kg) if profile.weight_kg else None,
        activity_level=profile.activity_level or None,
        meal_slots=list(nutrition.meal_slots or []),
        snacks_per_day=int(nutrition.snacks_per_day or 0),
        dietary_pattern=nutrition.dietary_pattern,
        allergies=_split(nutrition.allergies),
        dislikes=_split(nutrition.dislikes),
        favorites=_split(nutrition.favorite_foods),
        cuisines=_split(nutrition.cuisines),
        budget=budget,
        cooking_minutes=nutrition.cooking_minutes,
        cooking_skill=nutrition.cooking_skill,
        meal_prep=nutrition.meal_prep,
        fasting=nutrition.fasting_schedule,
        training_days=training_days,
        location=training.location or profile.training_location,
        equipment=training.equipment or profile.equipment or ["none"],
        experience=training.experience or profile.training_experience or "beginner",
        duration_minutes=training.duration_minutes or profile.session_minutes or 30,
        training_types=training.training_types or profile.training_types or ["mixed"],
        high_risk=estimate.high_risk,
        warnings=list(estimate.warnings),
    )
    return context, estimate
