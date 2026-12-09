from datetime import date, timedelta

from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from . import calculations
from .models import FitnessGoal, Profile, User


def signup_payload(**overrides):
    payload = {
        "first_name": "Amina",
        "last_name": "Benali",
        "email": "amina@example.com",
        "phone": "+212612345678",
        "password": "StrongPass!234",
        "password_confirmation": "StrongPass!234",
        "accepted_terms": True,
    }
    payload.update(overrides)
    return payload


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class SignupTests(TestCase):
    def setUp(self):
        cache.clear()  # keep request throttles from leaking between tests
        self.client = APIClient()

    def test_signup_creates_user_profile_and_session(self):
        response = self.client.post("/api/auth/signup/", signup_payload(), format="json")
        self.assertEqual(response.status_code, 201, response.data)
        user = User.objects.get(email="amina@example.com")
        self.assertTrue(user.check_password("StrongPass!234"))
        self.assertNotEqual(user.password, "StrongPass!234")
        self.assertTrue(Profile.objects.filter(user=user).exists())
        self.assertEqual(user.phone, "+212612345678")
        self.assertEqual(response.data["next_step"], "onboarding")
        self.assertTrue(response.data["onboarding"]["completed"] is False)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("verify-email", mail.outbox[0].body)

    def test_duplicate_email_is_rejected(self):
        self.client.post("/api/auth/signup/", signup_payload(), format="json")
        response = self.client.post(
            "/api/auth/signup/", signup_payload(phone="+212699999999"), format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.data["error"]["fields"])

    def test_duplicate_phone_is_rejected(self):
        self.client.post("/api/auth/signup/", signup_payload(), format="json")
        response = self.client.post(
            "/api/auth/signup/", signup_payload(email="other@example.com"), format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("phone", response.data["error"]["fields"])

    def test_password_mismatch_and_terms_are_validated(self):
        response = self.client.post(
            "/api/auth/signup/",
            signup_payload(password_confirmation="OtherPass!234"),
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("password_confirmation", response.data["error"]["fields"])

        response = self.client.post(
            "/api/auth/signup/", signup_payload(accepted_terms=False), format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("accepted_terms", response.data["error"]["fields"])

    def test_invalid_phone_and_short_password_are_rejected(self):
        response = self.client.post(
            "/api/auth/signup/", signup_payload(phone="123"), format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("phone", response.data["error"]["fields"])

        response = self.client.post(
            "/api/auth/signup/",
            signup_payload(email="new@example.com", phone="+212600000000", password="short", password_confirmation="short"),
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.data["error"]["fields"])


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class AuthFlowTests(TestCase):
    def setUp(self):
        cache.clear()  # keep request throttles from leaking between tests
        self.client = APIClient()
        self.client.post("/api/auth/signup/", signup_payload(), format="json")
        self.client.post("/api/auth/logout/")

    def test_protected_route_requires_login(self):
        response = self.client.get("/api/auth/me/")
        self.assertIn(response.status_code, (401, 403))

    def test_login_logout(self):
        response = self.client.post(
            "/api/auth/login/",
            {"email": "amina@example.com", "password": "StrongPass!234"},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(response.data["user"]["email"] == "amina@example.com")
        self.assertEqual(response.data["next_step"], "onboarding")

        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.status_code, 200)

        self.client.post("/api/auth/logout/")
        self.assertIn(self.client.get("/api/auth/me/").status_code, (401, 403))

    def test_login_does_not_reveal_which_field_is_wrong(self):
        wrong_password = self.client.post(
            "/api/auth/login/",
            {"email": "amina@example.com", "password": "WrongPass!234"},
            format="json",
        )
        unknown_user = self.client.post(
            "/api/auth/login/",
            {"email": "nobody@example.com", "password": "WrongPass!234"},
            format="json",
        )
        self.assertEqual(wrong_password.status_code, 401)
        self.assertEqual(unknown_user.status_code, 401)
        self.assertEqual(
            wrong_password.data["error"]["message"], unknown_user.data["error"]["message"]
        )

    def test_password_reset_flow_is_generic(self):
        known = self.client.post(
            "/api/auth/password/forgot/", {"email": "amina@example.com"}, format="json"
        )
        unknown = self.client.post(
            "/api/auth/password/forgot/", {"email": "ghost@example.com"}, format="json"
        )
        self.assertEqual(known.status_code, 200)
        self.assertEqual(known.data["detail"], unknown.data["detail"])
        reset_emails = [message for message in mail.outbox if "reset" in message.subject.lower()]
        self.assertEqual(len(reset_emails), 1)
        self.assertIn("reset-password", reset_emails[0].body)

        from .models import PasswordResetToken

        token = PasswordResetToken.objects.filter(used_at__isnull=True).first()
        reset = self.client.post(
            "/api/auth/password/reset/",
            {
                "token": token.token,
                "password": "NewStrong!234",
                "password_confirmation": "NewStrong!234",
            },
            format="json",
        )
        self.assertEqual(reset.status_code, 200)
        token.refresh_from_db()
        self.assertIsNotNone(token.used_at)
        login = self.client.post(
            "/api/auth/login/",
            {"email": "amina@example.com", "password": "NewStrong!234"},
            format="json",
        )
        self.assertEqual(login.status_code, 200)

    def test_invalid_reset_token_is_rejected(self):
        response = self.client.post(
            "/api/auth/password/reset/",
            {"token": "nope", "password": "NewStrong!234", "password_confirmation": "NewStrong!234"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)


class OnboardingTests(TestCase):
    def setUp(self):
        cache.clear()  # keep request throttles from leaking between tests
        self.client = APIClient()
        self.client.post("/api/auth/signup/", signup_payload(), format="json")

    def test_profile_persists_and_validates(self):
        dob = (date.today() - timedelta(days=365 * 30 + 20)).isoformat()
        response = self.client.patch(
            "/api/me/profile/",
            {
                "date_of_birth": dob,
                "height_cm": "170.5",
                "weight_kg": "72.0",
                "waist_cm": "80",
                "sex": "female",
                "activity_level": "moderate",
                "training_experience": "beginner",
                "training_frequency": 3,
                "sleep_hours": "7.5",
                "training_location": "home",
                "equipment": ["bodyweight", "bands"],
                "session_minutes": 30,
                "training_types": ["strength", "mobility"],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        profile = Profile.objects.get(user__email="amina@example.com")
        self.assertEqual(float(profile.height_cm), 170.5)
        self.assertEqual(profile.age, 30)
        self.assertEqual(profile.equipment, ["bodyweight", "bands"])
        self.assertTrue(response.data["estimates"]["available"] is False)

    def test_out_of_range_values_are_rejected(self):
        response = self.client.patch(
            "/api/me/profile/", {"height_cm": "300", "weight_kg": "5"}, format="json"
        )
        self.assertEqual(response.status_code, 400)
        fields = response.data["error"]["fields"]
        self.assertIn("height_cm", fields)
        self.assertIn("weight_kg", fields)

    def test_child_date_of_birth_is_rejected(self):
        dob = (date.today() - timedelta(days=365 * 10)).isoformat()
        response = self.client.patch("/api/me/profile/", {"date_of_birth": dob}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_cannot_complete_onboarding_without_body_data(self):
        response = self.client.patch(
            "/api/me/profile/", {"onboarding_completed": True}, format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_goal_and_preferences_round_trip(self):
        self.client.patch(
            "/api/me/profile/",
            {"date_of_birth": "1995-01-01", "height_cm": "170", "weight_kg": "72", "activity_level": "moderate"},
            format="json",
        )
        goal = self.client.put(
            "/api/me/goal/",
            {"goal_type": "weight_loss", "target_weight_kg": "66", "focus_note": "knees"},
            format="json",
        )
        self.assertEqual(goal.status_code, 201, goal.data)
        self.assertEqual(goal.data["goal"]["goal_type"], "weight_loss")
        self.assertTrue(goal.data["estimates"]["available"])

        nutrition = self.client.put(
            "/api/me/nutrition-preferences/",
            {
                "meal_slots": ["breakfast", "dinner"],
                "snacks_per_day": 1,
                "dietary_pattern": "vegetarian",
                "allergies": "peanuts",
                "dislikes": "olives",
                "cuisines": ["Moroccan"],
                "cooking_minutes": 25,
                "meal_prep": "quick",
                "fasting_schedule": "none",
            },
            format="json",
        )
        self.assertEqual(nutrition.status_code, 200, nutrition.data)
        self.assertEqual(nutrition.data["meal_slots"], ["breakfast", "dinner"])

        training = self.client.put(
            "/api/me/training-preferences/",
            {
                "days_per_week": 3,
                "preferred_days": [1, 3, 5],
                "location": "home",
                "equipment": ["dumbbells"],
                "experience": "beginner",
                "duration_minutes": 45,
                "training_types": ["strength", "cardio"],
            },
            format="json",
        )
        self.assertEqual(training.status_code, 200, training.data)
        profile = Profile.objects.get(user__email="amina@example.com")
        self.assertEqual(profile.session_minutes, 45)
        self.assertEqual(profile.equipment, ["dumbbells"])

    def test_bad_goal_and_meal_slots_are_rejected(self):
        self.client.patch(
            "/api/me/profile/",
            {"date_of_birth": "1995-01-01", "height_cm": "170", "weight_kg": "72", "activity_level": "moderate"},
            format="json",
        )
        bad_goal = self.client.put("/api/me/goal/", {"goal_type": "become_hulk"}, format="json")
        self.assertEqual(bad_goal.status_code, 400)

        same_target = self.client.put(
            "/api/me/goal/", {"goal_type": "weight_loss", "target_weight_kg": "80"}, format="json"
        )
        self.assertEqual(same_target.status_code, 400)

        no_meals = self.client.put(
            "/api/me/nutrition-preferences/", {"meal_slots": [], "snacks_per_day": 0}, format="json"
        )
        self.assertEqual(no_meals.status_code, 400)

        too_many_snacks = self.client.put(
            "/api/me/nutrition-preferences/", {"snacks_per_day": 5}, format="json"
        )
        self.assertEqual(too_many_snacks.status_code, 400)

    def test_data_export_and_account_delete(self):
        export = self.client.get("/api/me/export/")
        self.assertEqual(export.status_code, 200)
        self.assertIn("account", export.content.decode())

        wrong = self.client.post("/api/me/delete/", {"password": "nope"}, format="json")
        self.assertEqual(wrong.status_code, 400)
        ok = self.client.post(
            "/api/me/delete/", {"password": "StrongPass!234"}, format="json"
        )
        self.assertEqual(ok.status_code, 200)
        self.assertFalse(User.objects.filter(email="amina@example.com").exists())


class CalculationTests(TestCase):
    def test_bmi(self):
        self.assertEqual(calculations.bmi(80, 180), 24.7)
        self.assertIsNone(calculations.bmi(None, 180))
        self.assertIsNone(calculations.bmi(80, 0))
        self.assertIsNone(calculations.bmi(80, 400))
        self.assertEqual(calculations.bmi_category(17)[0], "underweight")
        self.assertEqual(calculations.bmi_category(22)[0], "healthy")
        self.assertEqual(calculations.bmi_category(27)[0], "overweight")
        self.assertEqual(calculations.bmi_category(31)[0], "obese")

    def test_bmr_mifflin_st_jeor(self):
        self.assertEqual(calculations.bmr(80, 180, 30, "male"), 1780)
        self.assertEqual(calculations.bmr(80, 180, 30, "female"), 1614)
        self.assertEqual(calculations.bmr(80, 180, 30, "unspecified"), 1697)
        self.assertIsNone(calculations.bmr(80, 180, None, "male"))
        self.assertIsNone(calculations.bmr(80, 180, 5, "male"))

    def test_tdee_and_activity_fallback(self):
        self.assertEqual(calculations.tdee(1780, "moderate"), 2759)
        self.assertEqual(calculations.tdee(1780, "unknown-level"), 2136)

    def test_calorie_safety_floor_and_high_risk(self):
        target, note = calculations.calorie_target(
            tdee_value=1900, goal_type="weight_loss", bmr_value=1500, sex="male"
        )
        # 0.85 * 1900 = 1615 is raised to the safe floor BMR * 1.1 = 1650.
        self.assertEqual(target, 1650)
        self.assertTrue(note)

        high_risk, note = calculations.calorie_target(
            tdee_value=1900, goal_type="weight_loss", bmr_value=1500, high_risk=True
        )
        self.assertEqual(high_risk, 1900)
        self.assertIn("professional", note)

    def test_goal_caps(self):
        # A deficit larger than 500 kcal is capped.
        target, _ = calculations.calorie_target(4000, "weight_loss", 2000, "male")
        self.assertEqual(target, 3500)
        gain, _ = calculations.calorie_target(2000, "weight_gain", 1800, "male")
        self.assertLessEqual(gain, 2400)

    def test_macros_are_plausible(self):
        macros = calculations.macro_targets(2200, 80, "weight_loss")
        self.assertGreaterEqual(macros["protein_g"]["min"], 128)
        self.assertLessEqual(macros["protein_g"]["max"], 176)
        self.assertGreater(macros["carbs_g"]["min"], 50)
        self.assertIsNone(calculations.macro_targets(None, 80, "weight_loss"))

    def test_progress_estimate_range(self):
        result = calculations.progress_estimate(
            "weight_loss", current_weight=80, target_weight=75, today=date(2026, 1, 1)
        )
        self.assertEqual(result["review_date"], "2026-01-29")
        self.assertGreater(result["weeks_to_target"]["min"], 0)
        self.assertIn("not a guaranteed timeline", result["note"])

    def test_missing_data_gives_partial_estimate(self):
        user = User.objects.create_user(
            email="p@example.com", password="StrongPass!234", first_name="P", last_name="Q", phone="+212611111111"
        )
        profile = Profile.objects.create(user=user, height_cm=170, weight_kg=70, activity_level="light")
        summary = calculations.build_estimate(profile, FitnessGoal(goal_type="weight_loss"))
        self.assertFalse(summary.available)
        self.assertEqual(summary.bmi, 24.2)
        self.assertIn("date_of_birth", summary.missing)
