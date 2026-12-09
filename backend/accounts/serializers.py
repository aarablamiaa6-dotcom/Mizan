"""Serializers: server-side validation for accounts, profiles, and preferences."""
import re
from datetime import date

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from . import calculations
from .models import (
    BodyAssessment,
    FitnessGoal,
    NutritionPreferences,
    Profile,
    TrainingPreferences,
    User,
)

PHONE_RE = re.compile(r"^\+?[0-9]{8,15}$")
MEAL_SLOT_CHOICES = {"breakfast", "lunch", "dinner"}
EQUIPMENT_VALUES = {value for value, _ in Profile.EQUIPMENT_CHOICES}
TRAINING_TYPES = {value for value, _ in Profile.TRAINING_TYPE_CHOICES}
DIET_PATTERNS = {value for value, _ in NutritionPreferences.DIET_CHOICES}
GOAL_VALUES = {value for value, _ in FitnessGoal.GOAL_CHOICES}
ACTIVITY_VALUES = {value for value, _ in Profile.ACTIVITY_CHOICES}
EXPERIENCE_VALUES = {value for value, _ in Profile.EXPERIENCE_CHOICES}
LOCATION_VALUES = {value for value, _ in Profile.LOCATION_CHOICES}


def normalize_phone(raw):
    cleaned = re.sub(r"[\s\-().]", "", (raw or "").strip())
    if cleaned.startswith("00"):
        cleaned = "+" + cleaned[2:]
    if not PHONE_RE.match(cleaned):
        raise serializers.ValidationError(
            "Enter a valid phone number with country code, for example +212 6 12 34 56 78."
        )
    return cleaned


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = ("id", "email", "first_name", "last_name", "phone", "email_verified", "full_name")
        read_only_fields = fields


class SignupSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=60)
    last_name = serializers.CharField(max_length=60)
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=24)
    password = serializers.CharField(write_only=True, min_length=8, max_length=128)
    password_confirmation = serializers.CharField(write_only=True, max_length=128)
    accepted_terms = serializers.BooleanField()

    def validate_first_name(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Enter your first name.")
        return value

    def validate_last_name(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Enter your last name.")
        return value

    def validate_email(self, value):
        value = User.objects.normalize_email(value).lower()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError(
                "This email address is already registered. Try signing in instead."
            )
        return value

    def validate_phone(self, value):
        normalized = normalize_phone(value)
        if User.objects.filter(phone=normalized).exists():
            raise serializers.ValidationError("This phone number is already registered.")
        return normalized

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirmation"]:
            raise serializers.ValidationError({"password_confirmation": "The passwords do not match."})
        if not attrs.get("accepted_terms"):
            raise serializers.ValidationError(
                {"accepted_terms": "Accept the terms, privacy policy, and health disclaimer."}
            )
        try:
            validate_password(attrs["password"])
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)}) from exc
        return attrs


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, max_length=128)

    def validate(self, attrs):
        attrs["email"] = attrs["email"].lower().strip()
        return attrs


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetPasswordSerializer(serializers.Serializer):
    token = serializers.CharField()
    password = serializers.CharField(write_only=True, min_length=8, max_length=128)
    password_confirmation = serializers.CharField(write_only=True, max_length=128)

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirmation"]:
            raise serializers.ValidationError({"password_confirmation": "The passwords do not match."})
        try:
            validate_password(attrs["password"])
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})
        return attrs


def _range_validator(field_name):
    low, high = calculations.INPUT_RANGES[field_name]

    def validate(value):
        if value is not None and not (low <= float(value) <= high):
            raise serializers.ValidationError(f"Enter a value between {low} and {high}.")
        return value

    return validate


class ProfileSerializer(serializers.ModelSerializer):
    age = serializers.IntegerField(read_only=True)
    high_risk = serializers.BooleanField(source="is_high_risk", read_only=True)

    class Meta:
        model = Profile
        fields = (
            "date_of_birth", "height_cm", "weight_kg", "target_weight_kg", "waist_cm", "sex",
            "activity_level", "training_experience", "training_frequency", "sleep_hours",
            "training_location", "equipment", "session_minutes", "training_types",
            "screening_answered", "has_medical_condition", "is_pregnant",
            "has_eating_disorder_history", "needs_professional_guidance", "screening_note",
            "onboarding_step", "onboarding_completed", "age", "high_risk",
        )
        read_only_fields = ("age", "high_risk")

    def validate_date_of_birth(self, value):
        if value is None:
            return value
        if value > date.today():
            raise serializers.ValidationError("The date of birth cannot be in the future.")
        years = calculations.build_age(value)
        if years < 13:
            raise serializers.ValidationError("You must be at least 13 years old to use MIZAN.")
        if years > 100:
            raise serializers.ValidationError("Check the date of birth you entered.")
        return value

    def validate_height_cm(self, value):
        return _range_validator("height_cm")(value)

    def validate_weight_kg(self, value):
        return _range_validator("weight_kg")(value)

    def validate_target_weight_kg(self, value):
        return _range_validator("target_weight_kg")(value)

    def validate_waist_cm(self, value):
        return _range_validator("waist_cm")(value)

    def validate_sleep_hours(self, value):
        return _range_validator("sleep_hours")(value)

    def validate_session_minutes(self, value):
        if value is not None and value not in (15, 30, 45, 60):
            raise serializers.ValidationError("Choose 15, 30, 45, or 60 minutes.")
        return value

    def validate_training_frequency(self, value):
        if value is not None and not (0 <= value <= 7):
            raise serializers.ValidationError("Choose a number of training days between 0 and 7.")
        return value

    def validate_equipment(self, value):
        unknown = [item for item in value if item not in EQUIPMENT_VALUES]
        if unknown:
            raise serializers.ValidationError(f"Unknown equipment: {', '.join(unknown)}.")
        return value

    def validate_training_types(self, value):
        unknown = [item for item in value if item not in TRAINING_TYPES]
        if unknown:
            raise serializers.ValidationError(f"Unknown training type: {', '.join(unknown)}.")
        return value

    def validate_screening_note(self, value):
        return (value or "")[:300]

    def validate(self, attrs):
        if attrs.get("onboarding_completed"):
            profile = self.instance
            merged = {
                "height_cm": attrs.get("height_cm", profile.height_cm),
                "weight_kg": attrs.get("weight_kg", profile.weight_kg),
                "date_of_birth": attrs.get("date_of_birth", profile.date_of_birth),
                "activity_level": attrs.get("activity_level", profile.activity_level),
            }
            missing = [key for key, value in merged.items() if not value]
            if missing:
                raise serializers.ValidationError(
                    {"onboarding_completed": "Complete the body and activity questions first."}
                )
        return attrs


class GoalSerializer(serializers.ModelSerializer):
    class Meta:
        model = FitnessGoal
        fields = ("id", "goal_type", "target_weight_kg", "focus_note", "is_active", "created_at")
        read_only_fields = ("id", "is_active", "created_at")

    def validate_goal_type(self, value):
        if value not in GOAL_VALUES:
            raise serializers.ValidationError("Choose one of the listed goals.")
        return value

    def validate_focus_note(self, value):
        return (value or "")[:200]

    def validate(self, attrs):
        goal_type = attrs.get("goal_type")
        target = attrs.get("target_weight_kg")
        profile = self.context["profile"]
        current = float(profile.weight_kg) if profile.weight_kg else None

        if goal_type in {"weight_loss", "weight_gain", "muscle_gain"} and target is None:
            attrs["target_weight_kg"] = None
        if target is not None and current:
            target = float(target)
            if goal_type == "weight_loss" and target >= current:
                raise serializers.ValidationError(
                    {"target_weight_kg": "For weight loss, choose a target below your current weight."}
                )
            if goal_type in {"weight_gain", "muscle_gain"} and target <= current:
                raise serializers.ValidationError(
                    {"target_weight_kg": "For weight gain, choose a target above your current weight."}
                )
            if abs(target - current) / current > 0.35:
                raise serializers.ValidationError(
                    {"target_weight_kg": "A change of more than 35% needs professional guidance."}
                )
        return attrs


class NutritionPreferencesSerializer(serializers.ModelSerializer):
    class Meta:
        model = NutritionPreferences
        fields = (
            "meal_slots", "snacks_per_day", "dietary_pattern", "other_pattern", "allergies",
            "dislikes", "favorite_foods", "cuisines", "budget_amount", "budget_period",
            "cooking_minutes", "cooking_skill", "meal_prep", "fasting_schedule", "updated_at",
        )
        read_only_fields = ("updated_at",)

    def validate_meal_slots(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Send a list of meal slots.")
        if not value:
            raise serializers.ValidationError("Select at least one main meal.")
        unknown = [slot for slot in value if slot not in MEAL_SLOT_CHOICES]
        if unknown:
            raise serializers.ValidationError(f"Unknown meal slot: {', '.join(unknown)}.")
        return list(dict.fromkeys(value))

    def validate_snacks_per_day(self, value):
        if value not in (0, 1, 2, 3):
            raise serializers.ValidationError("Choose 0, 1, 2, or 3 snacks per day.")
        return value

    def validate_dietary_pattern(self, value):
        if value not in DIET_PATTERNS:
            raise serializers.ValidationError("Choose a listed dietary pattern.")
        return value

    def validate_budget_amount(self, value):
        if value is not None and (float(value) <= 0 or float(value) > 100000):
            raise serializers.ValidationError("Enter a realistic budget amount.")
        return value

    def validate_cooking_minutes(self, value):
        if value is not None and not (5 <= value <= 180):
            raise serializers.ValidationError("Enter a cooking time between 5 and 180 minutes.")
        return value

    def validate_cuisines(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Send a list of cuisines.")
        return [str(item)[:40] for item in value][:8]


class TrainingPreferencesSerializer(serializers.ModelSerializer):
    class Meta:
        model = TrainingPreferences
        fields = (
            "days_per_week", "preferred_days", "location", "equipment", "experience",
            "duration_minutes", "training_types", "updated_at",
        )
        read_only_fields = ("updated_at",)

    def validate_days_per_week(self, value):
        if not (1 <= value <= 7):
            raise serializers.ValidationError("Choose between 1 and 7 training days.")
        return value

    def validate_preferred_days(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Send a list of weekdays.")
        days = []
        for item in value:
            try:
                day_number = int(item)
            except (TypeError, ValueError):
                raise serializers.ValidationError("Weekdays must be numbers from 1 to 7.")
            if not (1 <= day_number <= 7):
                raise serializers.ValidationError("Weekdays must be numbers from 1 to 7.")
            days.append(day_number)
        return sorted(set(days))

    def validate_duration_minutes(self, value):
        if value not in (15, 30, 45, 60):
            raise serializers.ValidationError("Choose 15, 30, 45, or 60 minutes.")
        return value

    def validate_equipment(self, value):
        unknown = [item for item in value if item not in EQUIPMENT_VALUES]
        if unknown:
            raise serializers.ValidationError(f"Unknown equipment: {', '.join(unknown)}.")
        return value

    def validate_training_types(self, value):
        unknown = [item for item in value if item not in TRAINING_TYPES]
        if unknown:
            raise serializers.ValidationError(f"Unknown training type: {', '.join(unknown)}.")
        return value

    def validate_location(self, value):
        if value and value not in LOCATION_VALUES:
            raise serializers.ValidationError("Choose home, gym, or outdoors.")
        return value

    def validate_experience(self, value):
        if value and value not in EXPERIENCE_VALUES:
            raise serializers.ValidationError("Choose beginner, intermediate, or advanced.")
        return value

    def validate(self, attrs):
        days = attrs.get("preferred_days")
        count = attrs.get("days_per_week", getattr(self.instance, "days_per_week", 3))
        if days and count and len(days) != count:
            raise serializers.ValidationError(
                {"preferred_days": "Choose the same number of days as your weekly training days."}
            )
        return attrs


class AssessmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = BodyAssessment
        fields = "__all__"
        read_only_fields = ("user", "recorded_at", "bmi", "bmr", "tdee", "age", "calculation_version")
