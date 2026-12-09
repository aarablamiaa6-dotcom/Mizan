"""Plan validation, AI configuration, ownership, and progress tests.

The AI provider is mocked. No test uses production data or a real API key.
"""
import json
from datetime import date, timedelta
from unittest import mock

from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts import calculations
from accounts.models import FitnessGoal, NutritionPreferences, Profile, TrainingPreferences, User

from . import ai_service, catalog, validation
from .context import PlanContext, build_context
from .models import AIPlan, Exercise, Meal, ProgressEntry, WorkoutDay


def sample_context(**overrides):
    values = dict(
        goal_type="weight_loss",
        goal_label="Weight loss",
        calorie_target=2000,
        macros={"protein_g": {"min": 128, "max": 176}},
        bmi=24.5,
        weight_kg=75.0,
        activity_level="moderate",
        meal_slots=["breakfast", "lunch", "dinner"],
        snacks_per_day=1,
        dietary_pattern="none",
        allergies=[],
        dislikes=[],
        favorites=[],
        cuisines=["Moroccan"],
        budget=None,
        cooking_minutes=30,
        cooking_skill="beginner",
        meal_prep="quick",
        fasting="none",
        training_days=[1, 3, 5],
        location="home",
        equipment=["dumbbells"],
        experience="beginner",
        duration_minutes=30,
        training_types=["strength"],
        high_risk=False,
    )
    values.update(overrides)
    return PlanContext(**values)


def make_meal(slot, calories, name="Lentil and vegetable bowl", items=None):
    protein = round(calories * 0.25 / 4)
    carbs = round(calories * 0.45 / 4)
    fat = round(calories * 0.30 / 9)
    return {
        "slot": slot,
        "name": name,
        "calories": calories,
        "protein_g": protein,
        "carbs_g": carbs,
        "fat_g": fat,
        "prep_minutes": 10,
        "items": items or [{"name": "Lentils", "quantity": 80, "unit": "g"}],
        "notes": "Simple and quick.",
        "substitutions": ["Swap lentils for chickpeas."],
    }


def build_week(context, meal_name="Lentil and vegetable bowl", training_override=None):
    slots = list(context.meal_slots) + ["snack"] * context.snacks_per_day
    per_meal = int((context.calorie_target or 2000) / max(len(slots), 1))
    training = set(training_override if training_override is not None else context.training_days)
    days = []
    for index in range(1, 8):
        day = {
            "day": index,
            "meals": [make_meal(slot, per_meal, meal_name) for slot in slots],
        }
        if index in training:
            day["workout"] = {
                "is_rest": False,
                "title": "Full body strength",
                "focus": "strength",
                "duration_minutes": context.duration_minutes,
                "exercises": [
                    {
                        "name": "Goblet squat",
                        "sets": 3,
                        "reps": "10-12",
                        "duration_seconds": None,
                        "rest_seconds": 60,
                        "instructions": "Sit back and down with a straight back, then stand.",
                    }
                ],
            }
        else:
            day["workout"] = {"is_rest": True, "title": "Rest and recover", "exercises": []}
        days.append(day)
    return {
        "summary": "A balanced week built around your targets.",
        "days": days,
        "shopping_list": [{"item": "Lentils", "quantity": "500 g"}],
        "notes": ["Cook once, eat twice."],
        "substitutions": ["Use chickpeas instead of lentils."],
    }


class ValidationTests(TestCase):
    def test_valid_week_passes(self):
        context = sample_context()
        self.assertEqual(validation.validate_week(build_week(context), context), [])

    def test_wrong_number_of_days_fails(self):
        context = sample_context()
        week = build_week(context)
        week["days"] = week["days"][:6]
        self.assertTrue(validation.validate_week(week, context))

    def test_meal_slot_mismatch_fails(self):
        context = sample_context(meal_slots=["breakfast", "lunch"])
        week = build_week(sample_context())
        errors = validation.validate_week(week, context)
        self.assertTrue(any("exactly these meals" in error for error in errors))

    def test_snack_count_mismatch_fails(self):
        context = sample_context(snacks_per_day=2)
        week = build_week(sample_context())
        errors = validation.validate_week(week, context)
        self.assertTrue(any("snacks" in error for error in errors))

    def test_workout_frequency_mismatch_fails(self):
        context = sample_context(training_days=[1, 3, 5])
        week = build_week(context, training_override=[1, 2, 3])
        errors = validation.validate_week(week, context)
        self.assertTrue(any("selected training days" in error for error in errors))

    def test_allergy_is_blocked(self):
        context = sample_context(allergies=["peanuts"], dislikes=["olive"])
        week = build_week(context, meal_name="Peanut noodles")
        errors = validation.validate_week(week, context)
        self.assertTrue(any("excluded or allergenic" in error for error in errors))

    def test_vegan_pattern_blocks_meat_and_dairy(self):
        context = sample_context(dietary_pattern="vegan")
        week = build_week(context, meal_name="Chicken with yogurt sauce")
        errors = validation.validate_week(week, context)
        self.assertTrue(any("excluded or allergenic" in error for error in errors))

    def test_calorie_tolerance_is_enforced(self):
        context = sample_context(calorie_target=2000)
        week = build_week(context)
        for meal in week["days"][0]["meals"]:
            meal["calories"] = int(meal["calories"] * 1.6)
        errors = validation.validate_week(week, context)
        self.assertTrue(any("target is" in error for error in errors))

    def test_unrealistic_calories_are_blocked(self):
        context = sample_context()
        week = build_week(context)
        for meal in week["days"][1]["meals"]:
            meal["calories"] = 60
        errors = validation.validate_week(week, context)
        self.assertTrue(any("safe minimum" in error for error in errors))

    def test_macro_mismatch_is_flagged(self):
        context = sample_context()
        week = build_week(context)
        week["days"][0]["meals"][0]["protein_g"] = 90
        errors = validation.validate_week(week, context)
        self.assertTrue(any("do not match" in error for error in errors))

    def test_workout_without_instructions_is_rejected(self):
        context = sample_context()
        week = build_week(context)
        week["days"][0]["workout"]["exercises"][0]["instructions"] = ""
        errors = validation.validate_week(week, context)
        self.assertTrue(any("no safe instructions" in error for error in errors))


class AIConfigurationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="ai@example.com", password="StrongPass!234", first_name="A", last_name="I", phone="+212622222222"
        )
        self.client.force_authenticate(self.user)

    @override_settings(AI_API_KEY="", AI_BASE_URL="", AI_MODEL="")
    def test_status_reports_missing_configuration_without_secrets(self):
        response = self.client.get("/api/me/ai-status/")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["configured"])
        self.assertIsNone(response.data["model"])
        self.assertNotIn("key", json.dumps(response.data).lower().replace("api_key", ""))

    @override_settings(AI_API_KEY="", AI_BASE_URL="https://example.invalid/v1", AI_MODEL="m")
    def test_generate_without_credentials_returns_503(self):
        Profile.objects.create(
            user=self.user,
            date_of_birth=date(1995, 1, 1),
            height_cm=175,
            weight_kg=80,
            activity_level="moderate",
            onboarding_completed=True,
        )
        FitnessGoal.objects.create(user=self.user, goal_type="weight_loss", is_active=True)
        NutritionPreferences.objects.create(user=self.user, meal_slots=["breakfast"], snacks_per_day=0)
        response = self.client.post("/api/plans/generate/", {}, format="json")
        self.assertEqual(response.status_code, 503)
        self.assertIn("AI_API_KEY", response.data["error"]["message"])


@override_settings(AI_API_KEY="test-key", AI_BASE_URL="https://example.invalid/v1", AI_MODEL="test-model")
class PlanLifecycleTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.user = self._make_user("owner@example.com", "+212633333333")
        self.client.force_authenticate(self.user)
        profile = Profile.objects.create(
            user=self.user,
            date_of_birth=date(1995, 1, 1),
            height_cm=178,
            weight_kg=82,
            activity_level="moderate",
            training_location="home",
            equipment=["dumbbells"],
            training_experience="beginner",
            session_minutes=30,
            training_types=["strength"],
            onboarding_completed=True,
        )
        profile.save()
        FitnessGoal.objects.create(
            user=self.user, goal_type="weight_loss", target_weight_kg=76, is_active=True
        )
        NutritionPreferences.objects.create(
            user=self.user,
            meal_slots=["breakfast", "lunch", "dinner"],
            snacks_per_day=1,
            dietary_pattern="none",
            allergies="peanuts",
            cuisines=["Moroccan"],
        )
        TrainingPreferences.objects.create(
            user=self.user,
            days_per_week=3,
            preferred_days=[1, 3, 5],
            location="home",
            equipment=["dumbbells"],
            experience="beginner",
            duration_minutes=30,
            training_types=["strength"],
        )

    def _make_user(self, email, phone):
        return User.objects.create_user(
            email=email, password="StrongPass!234", first_name="Test", last_name="User", phone=phone
        )

    def _generate(self):
        context, _ = build_context(self.user)
        week = build_week(context)
        return mock.patch.object(
            ai_service, "_call_provider", return_value=json.dumps(week)
        )

    def test_generation_saves_plan_and_dashboard_reads_it(self):
        with self._generate():
            response = self.client.post("/api/plans/generate/", {}, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        plan_id = response.data["plan"]["id"]
        plan = AIPlan.objects.get(pk=plan_id)
        self.assertEqual(plan.status, "active")
        self.assertEqual(plan.meals.count(), 7 * 4)
        self.assertEqual(plan.workout_days.filter(is_rest=False).count(), 3)
        self.assertEqual(plan.targets["goal_type"], "weight_loss")
        self.assertIsNotNone(plan.targets["tdee"])

        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data["next_step"], "dashboard")

        dash = self.client.get("/api/dashboard/")
        self.assertEqual(dash.status_code, 200, dash.data)
        self.assertEqual(len(dash.data["today"]["meals"]), 4)
        self.assertIsNotNone(dash.data["plan"])
        self.assertEqual(dash.data["adherence"]["workouts_planned"], 3)

    def test_invalid_ai_output_is_not_saved_and_retry_is_attempted(self):
        context, _ = build_context(self.user)
        broken = build_week(context)
        broken["days"] = broken["days"][:3]
        with mock.patch.object(
            ai_service, "_call_provider", return_value=json.dumps(broken)
        ) as provider:
            response = self.client.post("/api/plans/generate/", {}, format="json")
        self.assertEqual(response.status_code, 502)
        self.assertEqual(provider.call_count, 2)
        self.assertEqual(AIPlan.objects.count(), 0)

    def test_second_generation_keeps_history_and_archives_old_plan(self):
        with self._generate():
            first = self.client.post("/api/plans/generate/", {}, format="json")
        with self._generate():
            second = self.client.post("/api/plans/generate/", {}, format="json")
        self.assertEqual(second.status_code, 201)
        first_plan = AIPlan.objects.get(pk=first.data["plan"]["id"])
        self.assertEqual(first_plan.status, "archived")
        self.assertEqual(AIPlan.objects.filter(user=self.user).count(), 2)
        self.assertEqual(AIPlan.objects.filter(user=self.user, status="active").count(), 1)

        listing = self.client.get("/api/plans/")
        self.assertEqual(len(listing.data["results"]), 2)

        activate = self.client.post(f"/api/plans/{first_plan.id}/activate/")
        self.assertEqual(activate.status_code, 200)
        self.assertEqual(AIPlan.objects.filter(user=self.user, status="active").count(), 1)

    def test_regenerate_day_updates_one_day_and_records_history(self):
        with self._generate():
            created = self.client.post("/api/plans/generate/", {}, format="json")
        plan_id = created.data["plan"]["id"]
        context, _ = build_context(self.user)
        week = build_week(context)
        day = week["days"][1]
        with mock.patch.object(ai_service, "_call_provider", return_value=json.dumps({"day": day})):
            response = self.client.post(
                f"/api/plans/{plan_id}/days/2/regenerate/", {}, format="json"
            )
        self.assertEqual(response.status_code, 200, response.data)
        plan = AIPlan.objects.get(pk=plan_id)
        self.assertEqual(plan.meals.filter(day_index=2).count(), 4)
        self.assertEqual(plan.meals.filter(day_index=1).count(), 4)
        self.assertTrue(any(item["type"] == "day_regenerated" for item in plan.day_history))

    def test_replace_meal_keeps_slot_and_updates_nutrition(self):
        with self._generate():
            created = self.client.post("/api/plans/generate/", {}, format="json")
        plan = AIPlan.objects.get(pk=created.data["plan"]["id"])
        meal = plan.meals.filter(day_index=1).first()
        replacement = make_meal(meal.slot, meal.calories, "Chickpea tagine")
        with mock.patch.object(
            ai_service, "_call_provider", return_value=json.dumps({"meal": replacement})
        ):
            response = self.client.post(
                f"/api/plans/{plan.id}/meals/{meal.id}/replace/", {}, format="json"
            )
        self.assertEqual(response.status_code, 200, response.data)
        meal.refresh_from_db()
        self.assertEqual(meal.name, "Chickpea tagine")
        self.assertTrue(meal.items.exists())
        self.assertGreater(meal.calories, 0)

    def test_replace_meal_rejects_allergen(self):
        with self._generate():
            created = self.client.post("/api/plans/generate/", {}, format="json")
        plan = AIPlan.objects.get(pk=created.data["plan"]["id"])
        meal = plan.meals.filter(day_index=1).first()
        replacement = make_meal(meal.slot, meal.calories, "Peanut chicken")
        with mock.patch.object(
            ai_service, "_call_provider",
            side_effect=[
                json.dumps({"meal": replacement}),
                json.dumps({"meal": replacement}),
            ],
        ):
            response = self.client.post(
                f"/api/plans/{plan.id}/meals/{meal.id}/replace/", {}, format="json"
            )
        self.assertEqual(response.status_code, 502)
        meal.refresh_from_db()
        self.assertNotEqual(meal.name, "Peanut chicken")

    def test_replace_exercise_uses_catalog_without_ai(self):
        with self._generate():
            created = self.client.post("/api/plans/generate/", {}, format="json")
        plan = AIPlan.objects.get(pk=created.data["plan"]["id"])
        exercise = Exercise.objects.filter(workout_day__plan=plan).first()
        response = self.client.post(
            f"/api/plans/{plan.id}/exercises/{exercise.id}/replace/", {}, format="json"
        )
        self.assertEqual(response.status_code, 200, response.data)
        exercise.refresh_from_db()
        self.assertNotEqual(exercise.name, "Goblet squat")
        self.assertTrue(exercise.instructions)

    def test_today_completion_and_weekly_adherence(self):
        with self._generate():
            created = self.client.post("/api/plans/generate/", {}, format="json")
        plan = AIPlan.objects.get(pk=created.data["plan"]["id"])
        today = date.today()
        weekday = today.isoweekday()
        meal = plan.meals.filter(day_index=weekday).first()
        if meal is None:
            meal = plan.meals.filter(day_index=1).first()
            today = today - timedelta(days=weekday - 1)
        response = self.client.post(
            "/api/completions/meal/",
            {"meal_id": meal.id, "date": today.isoformat(), "completed": True},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        dash = self.client.get("/api/dashboard/", {"date": today.isoformat()})
        self.assertEqual(dash.status_code, 200)
        self.assertEqual(dash.data["adherence"]["meals_completed"], 1)

        undo = self.client.post(
            "/api/completions/meal/",
            {"meal_id": meal.id, "date": today.isoformat(), "completed": False},
            format="json",
        )
        self.assertEqual(undo.status_code, 200)
        self.assertEqual(MealCompletionCount(), 0)


def MealCompletionCount():
    from .models import MealCompletion

    return MealCompletion.objects.count()


class OwnershipTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.alice = User.objects.create_user(
            email="alice@example.com", password="StrongPass!234", first_name="A", last_name="L", phone="+212644444444"
        )
        self.bob = User.objects.create_user(
            email="bob@example.com", password="StrongPass!234", first_name="B", last_name="O", phone="+212655555555"
        )
        self.plan = AIPlan.objects.create(
            user=self.alice, version=1, status="active", goal_type="weight_loss", calorie_target=2000
        )
        self.meal = Meal.objects.create(plan=self.plan, day_index=1, slot="breakfast", name="Oats", calories=400)
        self.workout = WorkoutDay.objects.create(plan=self.plan, day_index=1, title="Strength")

    def test_other_user_cannot_read_plan(self):
        self.client.force_authenticate(self.bob)
        self.assertEqual(self.client.get(f"/api/plans/{self.plan.id}/").status_code, 404)
        self.assertEqual(self.client.get("/api/plans/active/").data["plan"], None)
        self.assertEqual(len(self.client.get("/api/plans/").data["results"]), 0)

    def test_other_user_cannot_change_plan(self):
        self.client.force_authenticate(self.bob)
        self.assertEqual(
            self.client.post(f"/api/plans/{self.plan.id}/activate/").status_code, 404
        )
        self.assertEqual(
            self.client.post(f"/api/plans/{self.plan.id}/meals/{self.meal.id}/replace/").status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                f"/api/plans/{self.plan.id}/exercises/{self.workout.id}/replace/"
            ).status_code,
            404,
        )

    def test_other_user_cannot_complete_meal_or_workout(self):
        self.client.force_authenticate(self.bob)
        self.assertEqual(
            self.client.post(
                "/api/completions/meal/",
                {"meal_id": self.meal.id, "date": date.today().isoformat()},
                format="json",
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                "/api/completions/workout/",
                {"workout_day_id": self.workout.id, "date": date.today().isoformat()},
                format="json",
            ).status_code,
            404,
        )

    def test_progress_is_isolated(self):
        ProgressEntry.objects.create(user=self.alice, measured_on=date.today(), weight_kg=70)
        self.client.force_authenticate(self.bob)
        self.assertEqual(len(self.client.get("/api/progress/").data["results"]), 0)


class ProgressTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="p@example.com", password="StrongPass!234", first_name="P", last_name="R", phone="+212666666666"
        )
        Profile.objects.create(user=self.user, height_cm=170, weight_kg=80, date_of_birth=date(1992, 5, 5))
        FitnessGoal.objects.create(user=self.user, goal_type="weight_loss", target_weight_kg=72, is_active=True)
        self.client.force_authenticate(self.user)

    def test_weight_logging_updates_profile_and_trend(self):
        first = self.client.post(
            "/api/progress/", {"measured_on": "2026-11-01", "weight_kg": 80.0}, format="json"
        )
        self.assertEqual(first.status_code, 201, first.data)
        second = self.client.post(
            "/api/progress/", {"measured_on": "2026-11-20", "weight_kg": 78.4, "note": "Good week"}, format="json"
        )
        self.assertEqual(second.status_code, 201)
        self.user.profile.refresh_from_db()
        self.assertEqual(float(self.user.profile.weight_kg), 78.4)

        listing = self.client.get("/api/progress/")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.data["summary"]["change_kg"], -1.6)
        self.assertEqual(len(listing.data["results"]), 2)

    def test_same_day_log_is_updated_not_duplicated(self):
        self.client.post("/api/progress/", {"measured_on": "2026-11-02", "weight_kg": 80.0}, format="json")
        second = self.client.post(
            "/api/progress/", {"measured_on": "2026-11-02", "weight_kg": 79.5}, format="json"
        )
        self.assertEqual(second.status_code, 200)
        self.assertEqual(ProgressEntry.objects.filter(user=self.user).count(), 1)

    def test_future_and_invalid_weights_are_rejected(self):
        future = (date.today() + timedelta(days=2)).isoformat()
        self.assertEqual(
            self.client.post("/api/progress/", {"measured_on": future, "weight_kg": 70}, format="json").status_code,
            400,
        )
        self.assertEqual(
            self.client.post("/api/progress/", {"measured_on": "2026-11-01", "weight_kg": 400}, format="json").status_code,
            400,
        )


class CatalogTests(TestCase):
    def test_replacement_respects_equipment_and_level(self):
        context = {"equipment": ["dumbbells"], "experience": "beginner"}
        workout = WorkoutDay(title="Upper body strength")
        exercise = Exercise(name="Dumbbell bench press", workout_day=workout)
        entry = catalog.replacement_for(exercise, context)
        self.assertIsNotNone(entry)
        self.assertIn("dumbbells", entry["equipment"])
        self.assertNotEqual(entry["name"], exercise.name)

    def test_no_equipment_returns_bodyweight_option(self):
        context = {"equipment": ["none"], "experience": "beginner"}
        workout = WorkoutDay(title="Strength")
        exercise = Exercise(name="Plank", workout_day=workout)
        entry = catalog.replacement_for(exercise, context)
        self.assertIsNotNone(entry)
        self.assertTrue({"none", "bodyweight"} & set(entry["equipment"]))
