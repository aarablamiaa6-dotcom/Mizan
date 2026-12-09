"""Authentication and account endpoints.

Every private endpoint filters by request.user. No endpoint accepts a user id
from the client.
"""
import logging

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.http import HttpResponse
from django.middleware.csrf import get_token
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from plans.models import AIPlan

from . import calculations
from .emails import send_password_reset_email, send_verification_email
from .services import active_goal, get_nutrition, get_profile, get_training
from .models import (
    BodyAssessment,
    EmailVerificationToken,
    FitnessGoal,
    NutritionPreferences,
    PasswordResetToken,
    Profile,
    TrainingPreferences,
    User,
)
from .serializers import (
    ForgotPasswordSerializer,
    GoalSerializer,
    LoginSerializer,
    NutritionPreferencesSerializer,
    ProfileSerializer,
    ResetPasswordSerializer,
    SignupSerializer,
    TrainingPreferencesSerializer,
    UserSerializer,
)

logger = logging.getLogger("mizan.accounts")

GENERIC_LOGIN_ERROR = "Email or password is incorrect."
GENERIC_RESET_MESSAGE = "If an account exists for this email, a reset link is on its way."


def next_step_for(user):
    """Decide where the user goes after authentication."""
    profile, _ = Profile.objects.get_or_create(user=user)
    if not profile.onboarding_completed:
        return "onboarding"
    if not AIPlan.objects.filter(user=user, status="active").exists():
        return "generate_plan"
    return "dashboard"


def account_payload(user):
    profile = getattr(user, "profile", None)
    return {
        "user": UserSerializer(user).data,
        "onboarding": {
            "completed": bool(profile and profile.onboarding_completed),
            "step": profile.onboarding_step if profile else 1,
        },
        "next_step": next_step_for(user),
    }


class CsrfView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({"csrfToken": get_token(request)})


class SignupView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "signup"

    @transaction.atomic
    def post(self, request):
        serializer = SignupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user = User.objects.create_user(
            email=data["email"],
            password=data["password"],
            first_name=data["first_name"],
            last_name=data["last_name"],
            phone=data["phone"],
        )
        Profile.objects.create(user=user)
        NutritionPreferences.objects.create(user=user, meal_slots=["breakfast", "lunch", "dinner"])
        TrainingPreferences.objects.create(user=user, preferred_days=[1, 3, 5])

        token = EmailVerificationToken.objects.create(user=user)
        send_verification_email(user, token.token)

        login(request, user)
        return Response(account_payload(user), status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(
            request,
            username=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
        )
        if user is None or not user.is_active:
            return Response(
                {"error": {"status": 401, "message": GENERIC_LOGIN_ERROR, "fields": {}}},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        login(request, user)
        return Response(account_payload(user))


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    def get(self, request):
        payload = account_payload(request.user)
        payload["email_verified"] = request.user.email_verified
        return Response(payload)


class VerifyEmailView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        token_value = (request.data.get("token") or "").strip()
        token = EmailVerificationToken.objects.filter(
            token=token_value, user=request.user
        ).first()
        if token is None or not token.is_valid:
            return Response(
                {"error": {"status": 400, "message": "This verification link is invalid or expired.", "fields": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        token.used_at = timezone.now()
        token.save(update_fields=["used_at"])
        request.user.email_verified = True
        request.user.save(update_fields=["email_verified"])
        return Response({"email_verified": True})


class ResendVerificationView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request):
        if not request.user.email_verified:
            token = EmailVerificationToken.objects.create(user=request.user)
            send_verification_email(request.user, token.token)
        return Response({"detail": "If your email is not verified, a new link has been sent."})


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.filter(email=serializer.validated_data["email"].lower()).first()
        if user is not None:
            token = PasswordResetToken.objects.create(user=user)
            send_password_reset_email(user, token.token)
        return Response({"detail": GENERIC_RESET_MESSAGE})


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token = PasswordResetToken.objects.filter(token=serializer.validated_data["token"]).first()
        if token is None or not token.is_valid:
            return Response(
                {"error": {"status": 400, "message": "This reset link is invalid or expired.", "fields": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        token.user.set_password(serializer.validated_data["password"])
        token.user.save(update_fields=["password"])
        token.used_at = timezone.now()
        token.save(update_fields=["used_at"])
        PasswordResetToken.objects.filter(user=token.user, used_at__isnull=True).exclude(
            pk=token.pk
        ).update(used_at=timezone.now())
        return Response({"detail": "Your password has been updated. You can sign in now."})



class ProfileView(APIView):
    def get(self, request):
        profile = get_profile(request.user)
        return Response(ProfileSerializer(profile).data)

    @transaction.atomic
    def patch(self, request):
        profile = get_profile(request.user)
        serializer = ProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        profile.refresh_from_db()
        if profile.onboarding_completed and profile.has_body_data:
            _snapshot(profile, active_goal(request.user))
        return Response(
            {
                "profile": ProfileSerializer(profile).data,
                "estimates": calculations.build_estimate(profile, active_goal(request.user)).as_dict(),
            }
        )


def _snapshot(profile, goal):
    """Store a measurement snapshot for the calculation history."""
    value = calculations.bmi(profile.weight_kg, profile.height_cm)
    if value is None or not profile.age:
        return None
    return BodyAssessment.objects.create(
        user=profile.user,
        height_cm=profile.height_cm,
        weight_kg=profile.weight_kg,
        waist_cm=profile.waist_cm,
        age=profile.age,
        sex=profile.sex,
        bmi=value,
        bmr=calculations.bmr(profile.weight_kg, profile.height_cm, profile.age, profile.sex),
        tdee=calculations.tdee(
            calculations.bmr(profile.weight_kg, profile.height_cm, profile.age, profile.sex),
            profile.activity_level,
        ),
        calculation_version=calculations.CALCULATION_VERSION,
    )


class GoalView(APIView):
    def get(self, request):
        goal = active_goal(request.user)
        return Response(GoalSerializer(goal).data if goal else None)

    @transaction.atomic
    def put(self, request):
        profile = get_profile(request.user)
        serializer = GoalSerializer(data=request.data, context={"profile": profile})
        serializer.is_valid(raise_exception=True)
        FitnessGoal.objects.filter(user=request.user, is_active=True).update(is_active=False)
        goal = serializer.save(user=request.user, is_active=True)
        return Response(
            {
                "goal": GoalSerializer(goal).data,
                "estimates": calculations.build_estimate(profile, goal).as_dict(),
            },
            status=status.HTTP_201_CREATED,
        )


class NutritionPreferencesView(APIView):
    def get(self, request):
        return Response(NutritionPreferencesSerializer(get_nutrition(request.user)).data)

    def put(self, request):
        prefs = get_nutrition(request.user)
        serializer = NutritionPreferencesSerializer(prefs, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class TrainingPreferencesView(APIView):
    def get(self, request):
        return Response(TrainingPreferencesSerializer(get_training(request.user)).data)

    @transaction.atomic
    def put(self, request):
        prefs = get_training(request.user)
        serializer = TrainingPreferencesSerializer(prefs, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        # Keep the lifestyle answers on the profile in step with training preferences.
        profile = get_profile(request.user)
        for field in ("location", "equipment", "experience", "training_types"):
            if field in serializer.validated_data:
                setattr(profile, field, serializer.validated_data[field])
        if "duration_minutes" in serializer.validated_data:
            profile.session_minutes = serializer.validated_data["duration_minutes"]
        if "days_per_week" in serializer.validated_data:
            profile.training_frequency = serializer.validated_data["days_per_week"]
        if "experience" in serializer.validated_data:
            profile.training_experience = serializer.validated_data["experience"]
        profile.save()
        return Response(serializer.data)


class EstimatesView(APIView):
    def get(self, request):
        profile = get_profile(request.user)
        return Response(calculations.build_estimate(profile, active_goal(request.user)).as_dict())


class ExportView(APIView):
    """Download all personal data as JSON."""

    def get(self, request):
        import json

        user = request.user
        profile = get_profile(user)
        nutrition = get_nutrition(user)
        training = get_training(user)
        data = {
            "exported_at": timezone.now().isoformat(),
            "account": UserSerializer(user).data,
            "profile": ProfileSerializer(profile).data,
            "goals": GoalSerializer(FitnessGoal.objects.filter(user=user), many=True).data,
            "nutrition_preferences": NutritionPreferencesSerializer(nutrition).data,
            "training_preferences": TrainingPreferencesSerializer(training).data,
            "assessments": [
                {
                    "recorded_at": item.recorded_at.isoformat(),
                    "height_cm": str(item.height_cm),
                    "weight_kg": str(item.weight_kg),
                    "waist_cm": str(item.waist_cm) if item.waist_cm else None,
                    "bmi": str(item.bmi),
                    "bmr": item.bmr,
                    "tdee": item.tdee,
                }
                for item in BodyAssessment.objects.filter(user=user)
            ],
        }
        from plans.views import collect_user_data

        data.update(collect_user_data(user))
        response = HttpResponse(
            json.dumps(data, indent=2, default=str), content_type="application/json"
        )
        response["Content-Disposition"] = 'attachment; filename="mizan-data-export.json"'
        return response


class AccountDeleteView(APIView):
    """Delete the account and all owned data. Requires the password."""

    def post(self, request):
        password = request.data.get("password") or ""
        if not request.user.check_password(password):
            return Response(
                {"error": {"status": 400, "message": "Password is incorrect.", "fields": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = request.user
        logout(request)
        user.delete()
        return Response({"detail": "Your account and data were deleted."})


class ChangePasswordView(APIView):
    def post(self, request):
        current = request.data.get("current_password") or ""
        new_password = request.data.get("password") or ""
        confirmation = request.data.get("password_confirmation") or ""
        if not request.user.check_password(current):
            return Response(
                {"error": {"status": 400, "message": "Current password is incorrect.", "fields": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if new_password != confirmation:
            return Response(
                {"error": {"status": 400, "message": "The new passwords do not match.", "fields": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            validate_password(new_password, request.user)
        except DjangoValidationError as exc:
            return Response(
                {"error": {"status": 400, "message": " ".join(exc.messages), "fields": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        request.user.set_password(new_password)
        request.user.save(update_fields=["password"])
        from django.contrib.auth import update_session_auth_hash

        update_session_auth_hash(request, request.user)
        return Response({"detail": "Password updated."})


class AiStatusView(APIView):
    """Tell the UI whether the AI provider is configured. Never returns the key."""

    def get(self, request):
        from plans.ai_service import provider_status

        return Response(provider_status())
