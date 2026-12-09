"""Account, profile, preferences, and measurement models.

Every private record has an owner FK and is always filtered by that owner in
the API layer.
"""
import secrets
from datetime import date, timedelta

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


def make_token() -> str:
    return secrets.token_urlsafe(32)


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("An email address is required.")
        user = self.model(email=self.normalize_email(email).lower(), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("email_verified", True)
        extra.setdefault("first_name", "Admin")
        extra.setdefault("last_name", "User")
        extra.setdefault("phone", "")
        return self.create_user(email, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=60)
    last_name = models.CharField(max_length=60)
    phone = models.CharField(max_length=24, unique=True)
    email_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = UserManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        ordering = ["-date_joined"]

    def __str__(self):
        return self.email

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()


class EmailVerificationToken(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="email_tokens")
    token = models.CharField(max_length=64, unique=True, default=make_token)
    created_at = models.DateTimeField(auto_now_add=True)
    used_at = models.DateTimeField(null=True, blank=True)

    @property
    def is_valid(self):
        return self.used_at is None and timezone.now() - self.created_at < timedelta(days=2)


class PasswordResetToken(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reset_tokens")
    token = models.CharField(max_length=64, unique=True, default=make_token)
    created_at = models.DateTimeField(auto_now_add=True)
    used_at = models.DateTimeField(null=True, blank=True)

    @property
    def is_valid(self):
        return self.used_at is None and timezone.now() - self.created_at < timedelta(hours=2)


class Profile(models.Model):
    """Body and lifestyle answers from the onboarding wizard."""

    SEX_CHOICES = [("male", "Male"), ("female", "Female"), ("unspecified", "Prefer not to say")]
    ACTIVITY_CHOICES = [
        ("sedentary", "Sedentary"),
        ("light", "Lightly active"),
        ("moderate", "Moderately active"),
        ("very_active", "Very active"),
    ]
    EXPERIENCE_CHOICES = [("beginner", "Beginner"), ("intermediate", "Intermediate"), ("advanced", "Advanced")]
    LOCATION_CHOICES = [("home", "Home"), ("gym", "Gym"), ("outdoors", "Outdoors")]
    EQUIPMENT_CHOICES = [
        ("none", "No equipment"),
        ("bodyweight", "Bodyweight only"),
        ("dumbbells", "Dumbbells"),
        ("bands", "Resistance bands"),
        ("machines", "Machines"),
        ("full_gym", "Full gym"),
    ]
    TRAINING_TYPE_CHOICES = [
        ("strength", "Strength"),
        ("cardio", "Cardio"),
        ("mobility", "Mobility"),
        ("mixed", "Mixed"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    date_of_birth = models.DateField(null=True, blank=True)
    height_cm = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    weight_kg = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    target_weight_kg = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    waist_cm = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    sex = models.CharField(max_length=16, choices=SEX_CHOICES, default="unspecified")

    activity_level = models.CharField(max_length=20, choices=ACTIVITY_CHOICES, blank=True)
    training_experience = models.CharField(max_length=20, choices=EXPERIENCE_CHOICES, blank=True)
    training_frequency = models.PositiveSmallIntegerField(null=True, blank=True)
    sleep_hours = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True)
    training_location = models.CharField(max_length=20, choices=LOCATION_CHOICES, blank=True)
    equipment = models.JSONField(default=list, blank=True)
    session_minutes = models.PositiveSmallIntegerField(null=True, blank=True)
    training_types = models.JSONField(default=list, blank=True)

    # Optional health screening. Answered only when the user chooses to.
    screening_answered = models.BooleanField(default=False)
    has_medical_condition = models.BooleanField(default=False)
    is_pregnant = models.BooleanField(default=False)
    has_eating_disorder_history = models.BooleanField(default=False)
    needs_professional_guidance = models.BooleanField(default=False)
    screening_note = models.CharField(max_length=300, blank=True)

    onboarding_step = models.PositiveSmallIntegerField(default=1)
    onboarding_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def age(self):
        if not self.date_of_birth:
            return None
        today = date.today()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )

    @property
    def is_high_risk(self):
        return bool(
            self.is_pregnant
            or self.has_eating_disorder_history
            or self.has_medical_condition
            or self.needs_professional_guidance
        )

    @property
    def has_body_data(self):
        return bool(self.height_cm and self.weight_kg and self.age)


class BodyAssessment(models.Model):
    """Snapshot of the measurements used for a calculation run."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="assessments")
    recorded_at = models.DateTimeField(auto_now_add=True)
    height_cm = models.DecimalField(max_digits=5, decimal_places=1)
    weight_kg = models.DecimalField(max_digits=5, decimal_places=1)
    waist_cm = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    age = models.PositiveSmallIntegerField()
    sex = models.CharField(max_length=16, default="unspecified")
    bmi = models.DecimalField(max_digits=5, decimal_places=2)
    bmr = models.PositiveIntegerField(null=True, blank=True)
    tdee = models.PositiveIntegerField(null=True, blank=True)
    calculation_version = models.CharField(max_length=20, default="1.0")

    class Meta:
        ordering = ["-recorded_at"]


class FitnessGoal(models.Model):
    GOAL_CHOICES = [
        ("weight_loss", "Weight loss"),
        ("weight_gain", "Weight gain"),
        ("muscle_gain", "Muscle gain"),
        ("recomposition", "Body recomposition"),
        ("maintenance", "Weight maintenance"),
        ("general_fitness", "General fitness"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="goals")
    goal_type = models.CharField(max_length=32, choices=GOAL_CHOICES)
    target_weight_kg = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    focus_note = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "is_active"])]


class NutritionPreferences(models.Model):
    DIET_CHOICES = [
        ("none", "No restriction"),
        ("vegetarian", "Vegetarian"),
        ("vegan", "Vegan"),
        ("pescatarian", "Pescatarian"),
        ("halal", "Halal"),
        ("gluten_free", "Gluten free"),
        ("lactose_free", "Lactose free"),
        ("other", "Other"),
    ]
    BUDGET_PERIODS = [("day", "Per day"), ("week", "Per week")]
    SKILL_CHOICES = [("beginner", "Beginner"), ("confident", "Confident"), ("advanced", "Advanced")]
    PREP_CHOICES = [
        ("quick", "Quick meals"),
        ("batch", "Batch cooking"),
        ("flexible", "Flexible"),
    ]
    FASTING_CHOICES = [
        ("none", "No fasting schedule"),
        ("16_8", "16:8 time-restricted eating"),
        ("12_12", "12:12 time-restricted eating"),
        ("ramadan", "Ramadan-style eating"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="nutrition")
    meal_slots = models.JSONField(default=list)  # subset of breakfast/lunch/dinner
    snacks_per_day = models.PositiveSmallIntegerField(default=0)
    dietary_pattern = models.CharField(max_length=32, choices=DIET_CHOICES, default="none")
    other_pattern = models.CharField(max_length=80, blank=True)
    allergies = models.CharField(max_length=400, blank=True)
    dislikes = models.CharField(max_length=400, blank=True)
    favorite_foods = models.CharField(max_length=400, blank=True)
    cuisines = models.JSONField(default=list)
    budget_amount = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    budget_period = models.CharField(max_length=10, choices=BUDGET_PERIODS, blank=True)
    cooking_minutes = models.PositiveSmallIntegerField(null=True, blank=True)
    cooking_skill = models.CharField(max_length=20, choices=SKILL_CHOICES, blank=True)
    meal_prep = models.CharField(max_length=20, choices=PREP_CHOICES, blank=True)
    fasting_schedule = models.CharField(max_length=20, choices=FASTING_CHOICES, default="none")
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def snack_slots(self):
        return [f"snack_{index + 1}" for index in range(self.snacks_per_day)]

    @property
    def required_slots(self):
        return list(self.meal_slots) + self.snack_slots


class TrainingPreferences(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="training")
    days_per_week = models.PositiveSmallIntegerField(default=3)
    preferred_days = models.JSONField(default=list)  # 1 = Monday ... 7 = Sunday
    location = models.CharField(max_length=20, blank=True)
    equipment = models.JSONField(default=list)
    experience = models.CharField(max_length=20, blank=True)
    duration_minutes = models.PositiveSmallIntegerField(default=30)
    training_types = models.JSONField(default=list)
    updated_at = models.DateTimeField(auto_now=True)
