"""Generated plans, meals, workouts, progress, and completion records.

Ownership is always via `user` (plans, progress) or `plan.user` (meals,
workouts). Plans are versioned and never overwritten silently.
"""
from django.db import models
from django.db.models import Q
from django.utils import timezone


class AIPlan(models.Model):
    STATUS_CHOICES = [
        ("active", "Active"),
        ("archived", "Archived"),
        ("failed", "Failed"),
    ]

    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="plans")
    version = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="archived")
    goal_type = models.CharField(max_length=32)
    goal_label = models.CharField(max_length=40, blank=True)
    calorie_target = models.PositiveIntegerField(null=True, blank=True)
    targets = models.JSONField(default=dict)  # calories + macro ranges from the calculation engine
    week_start = models.DateField(null=True, blank=True)
    summary = models.TextField(blank=True)
    notes = models.JSONField(default=list)
    shopping_list = models.JSONField(default=list)
    substitutions = models.JSONField(default=list)
    day_history = models.JSONField(default=list)  # trace of replaced days/meals/exercises
    provider_model = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "version"], name="unique_plan_version"),
            models.UniqueConstraint(
                fields=["user"], condition=Q(status="active"), name="one_active_plan_per_user"
            ),
        ]

    def __str__(self):
        return f"Plan v{self.version} for {self.user_id}"

    @property
    def training_day_count(self):
        return self.workout_days.filter(is_rest=False).count()


class Meal(models.Model):
    SLOT_CHOICES = [
        ("breakfast", "Breakfast"),
        ("lunch", "Lunch"),
        ("dinner", "Dinner"),
        ("snack", "Snack"),
    ]

    plan = models.ForeignKey(AIPlan, on_delete=models.CASCADE, related_name="meals")
    day_index = models.PositiveSmallIntegerField()  # 1 = Monday ... 7 = Sunday
    slot = models.CharField(max_length=16, choices=SLOT_CHOICES)
    label = models.CharField(max_length=60, blank=True)
    name = models.CharField(max_length=160)
    calories = models.PositiveIntegerField(default=0)
    protein_g = models.PositiveIntegerField(default=0)
    carbs_g = models.PositiveIntegerField(default=0)
    fat_g = models.PositiveIntegerField(default=0)
    prep_minutes = models.PositiveSmallIntegerField(null=True, blank=True)
    notes = models.CharField(max_length=400, blank=True)
    substitutions = models.JSONField(default=list)
    order_index = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["day_index", "order_index", "id"]
        indexes = [models.Index(fields=["plan", "day_index"])]


class MealItem(models.Model):
    meal = models.ForeignKey(Meal, on_delete=models.CASCADE, related_name="items")
    name = models.CharField(max_length=120)
    quantity = models.DecimalField(max_digits=7, decimal_places=1, null=True, blank=True)
    unit = models.CharField(max_length=20, blank=True)
    note = models.CharField(max_length=160, blank=True)
    order_index = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order_index", "id"]


class WorkoutDay(models.Model):
    plan = models.ForeignKey(AIPlan, on_delete=models.CASCADE, related_name="workout_days")
    day_index = models.PositiveSmallIntegerField()
    is_rest = models.BooleanField(default=False)
    title = models.CharField(max_length=120)
    focus = models.CharField(max_length=60, blank=True)
    duration_minutes = models.PositiveSmallIntegerField(null=True, blank=True)
    notes = models.CharField(max_length=400, blank=True)

    class Meta:
        ordering = ["day_index"]
        constraints = [
            models.UniqueConstraint(fields=["plan", "day_index"], name="unique_workout_day")
        ]


class Exercise(models.Model):
    workout_day = models.ForeignKey(WorkoutDay, on_delete=models.CASCADE, related_name="exercises")
    name = models.CharField(max_length=120)
    sets = models.PositiveSmallIntegerField(null=True, blank=True)
    reps = models.CharField(max_length=32, blank=True)
    duration_seconds = models.PositiveIntegerField(null=True, blank=True)
    rest_seconds = models.PositiveIntegerField(null=True, blank=True)
    instructions = models.CharField(max_length=600, blank=True)
    order_index = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order_index", "id"]


class ProgressEntry(models.Model):
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="progress")
    measured_on = models.DateField(default=timezone.localdate)
    weight_kg = models.DecimalField(max_digits=5, decimal_places=1)
    waist_cm = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    note = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-measured_on"]
        constraints = [
            models.UniqueConstraint(fields=["user", "measured_on"], name="one_entry_per_day")
        ]


class MealCompletion(models.Model):
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="meal_completions")
    meal = models.ForeignKey(Meal, on_delete=models.CASCADE, related_name="completions")
    completed_on = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["meal", "completed_on"], name="unique_meal_completion"),
        ]
        indexes = [models.Index(fields=["user", "completed_on"], name="meal_comp_user_date_idx")]


class WorkoutCompletion(models.Model):
    user = models.ForeignKey(
        "accounts.User", on_delete=models.CASCADE, related_name="workout_completions"
    )
    workout_day = models.ForeignKey(
        WorkoutDay, on_delete=models.CASCADE, related_name="completions"
    )
    completed_on = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["workout_day", "completed_on"], name="unique_workout_completion"
            ),
        ]
        indexes = [models.Index(fields=["user", "completed_on"], name="wkt_comp_user_date_idx")]
