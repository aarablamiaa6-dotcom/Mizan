"""Small shared helpers for account objects."""
from .models import FitnessGoal, NutritionPreferences, Profile, TrainingPreferences


def get_profile(user):
    profile, _ = Profile.objects.get_or_create(user=user)
    return profile


def get_nutrition(user):
    prefs, _ = NutritionPreferences.objects.get_or_create(
        user=user, defaults={"meal_slots": ["breakfast", "lunch", "dinner"]}
    )
    return prefs


def get_training(user):
    prefs, _ = TrainingPreferences.objects.get_or_create(
        user=user, defaults={"preferred_days": [1, 3, 5]}
    )
    return prefs


def active_goal(user):
    return FitnessGoal.objects.filter(user=user, is_active=True).first()
