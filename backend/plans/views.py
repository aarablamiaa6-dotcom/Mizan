"""Plan generation, plan management, progress, and completion endpoints."""
import logging
from datetime import date, timedelta

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts import calculations
from accounts.services import active_goal, get_profile

from . import ai_service, catalog
from .context import build_context
from .models import (
    AIPlan,
    Exercise,
    Meal,
    MealCompletion,
    ProgressEntry,
    WorkoutCompletion,
    WorkoutDay,
)
from .serializers import (
    MealSerializer,
    PlanDetailSerializer,
    PlanSummarySerializer,
    ProgressEntrySerializer,
    WorkoutDaySerializer,
)

logger = logging.getLogger("mizan.plans")


def parse_date(raw, default=None):
    if not raw:
        return default or timezone.localdate()
    try:
        return date.fromisoformat(str(raw))
    except ValueError:
        return None


def get_plan(user, plan_id):
    return get_object_or_404(AIPlan, pk=plan_id, user=user)


def active_plan(user):
    return AIPlan.objects.filter(user=user, status="active").first()


def plan_day_snapshot(plan, day_index):
    """The stored day as a plain dict, used as AI input when regenerating."""
    meals = plan.meals.filter(day_index=day_index)
    workout = plan.workout_days.filter(day_index=day_index).first()
    return {
        "day": day_index,
        "meals": [
            {
                "slot": meal.slot,
                "name": meal.name,
                "calories": meal.calories,
                "protein_g": meal.protein_g,
                "carbs_g": meal.carbs_g,
                "fat_g": meal.fat_g,
                "items": [{"name": item.name, "quantity": float(item.quantity or 0), "unit": item.unit} for item in meal.items.all()],
            }
            for meal in meals
        ],
        "workout": {
            "is_rest": workout.is_rest if workout else True,
            "title": workout.title if workout else "Rest",
            "focus": workout.focus if workout else "",
            "duration_minutes": workout.duration_minutes if workout else None,
            "exercises": [
                {
                    "name": exercise.name,
                    "sets": exercise.sets,
                    "reps": exercise.reps,
                    "duration_seconds": exercise.duration_seconds,
                    "rest_seconds": exercise.rest_seconds,
                    "instructions": exercise.instructions,
                }
                for exercise in (workout.exercises.all() if workout else [])
            ],
        },
    }


def readiness_errors(user):
    profile = get_profile(user)
    goal = active_goal(user)
    nutrition = getattr(user, "nutrition", None)
    errors = []
    if not profile.onboarding_completed:
        errors.append("Complete your onboarding before generating a plan.")
    if not profile.has_body_data:
        errors.append("Add your date of birth, height, and weight.")
    if goal is None:
        errors.append("Choose a goal first.")
    if nutrition is None or not nutrition.meal_slots:
        errors.append("Choose at least one meal slot.")
    return errors


def bad_request(message, details=None):
    payload = {"error": {"status": 400, "message": message, "fields": {}, "details": details or []}}
    return Response(payload, status=status.HTTP_400_BAD_REQUEST)


def ai_error_response(exc):
    return Response(exc.as_payload(), status=exc.status)


class GeneratePlanView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai_generate"

    def post(self, request):
        errors = readiness_errors(request.user)
        if errors:
            return bad_request(" ".join(errors))
        context, estimate = build_context(request.user)
        if not estimate.available or not context.calorie_target:
            return bad_request(
                "The nutrition estimate is not available yet. "
                "Check your height, weight, age, and activity level."
            )
        try:
            data = ai_service.generate_week(context)
        except ai_service.AIError as exc:
            return ai_error_response(exc)
        plan = ai_service.save_week(request.user, data, context, estimate)
        return Response(
            {"plan": PlanDetailSerializer(plan).data, "ai": ai_service.provider_status()},
            status=status.HTTP_201_CREATED,
        )


class PlanListView(APIView):
    def get(self, request):
        plans = AIPlan.objects.filter(user=request.user).order_by("-created_at")
        return Response({"results": PlanSummarySerializer(plans, many=True).data})


class PlanDetailView(APIView):
    def get(self, request, plan_id):
        plan = get_plan(request.user, plan_id)
        return Response(PlanDetailSerializer(plan).data)


class ActivePlanView(APIView):
    def get(self, request):
        plan = active_plan(request.user)
        if plan is None:
            return Response({"plan": None})
        return Response({"plan": PlanDetailSerializer(plan).data})


class ActivatePlanView(APIView):
    @transaction.atomic
    def post(self, request, plan_id):
        plan = get_plan(request.user, plan_id)
        AIPlan.objects.filter(user=request.user, status="active").exclude(pk=plan.pk).update(
            status="archived"
        )
        plan.status = "active"
        plan.save(update_fields=["status", "updated_at"])
        return Response(PlanDetailSerializer(plan).data)


class DeletePlanView(APIView):
    """Remove one plan from history. The active plan cannot be deleted."""

    def delete(self, request, plan_id):
        plan = get_plan(request.user, plan_id)
        if plan.status == "active":
            return bad_request("Make another plan active before deleting this one.")
        plan.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class RegenerateDayView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai_edit"

    @transaction.atomic
    def post(self, request, plan_id, day):
        plan = get_plan(request.user, plan_id)
        if day not in range(1, 8):
            return bad_request("Choose a day from 1 to 7.")
        context, _ = build_context(request.user)
        snapshot = plan_day_snapshot(plan, day)
        try:
            new_day = ai_service.generate_day(context, day, snapshot)
        except ai_service.AIError as exc:
            return ai_error_response(exc)
        plan.day_history = (plan.day_history or []) + [
            {
                "type": "day_regenerated",
                "day": day,
                "at": timezone.now().isoformat(),
                "previous": snapshot,
            }
        ][-20:]
        plan.save(update_fields=["day_history", "updated_at"])
        ai_service.save_day(plan, new_day)
        return Response(PlanDetailSerializer(plan).data)


class ReplaceMealView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai_edit"

    @transaction.atomic
    def post(self, request, plan_id, meal_id):
        plan = get_plan(request.user, plan_id)
        meal = get_object_or_404(Meal, pk=meal_id, plan=plan)
        context, _ = build_context(request.user)
        label = meal.label or meal.slot.title()
        try:
            data = ai_service.generate_meal(context, meal.slot, meal, label.lower())
        except ai_service.AIError as exc:
            return ai_error_response(exc)
        plan.day_history = (plan.day_history or []) + [
            {
                "type": "meal_replaced",
                "day": meal.day_index,
                "at": timezone.now().isoformat(),
                "previous": {"name": meal.name, "calories": meal.calories},
            }
        ][-20:]
        plan.save(update_fields=["day_history", "updated_at"])
        ai_service.save_replacement_meal(plan, meal, data)
        meal.refresh_from_db()
        return Response({"meal": MealSerializer(meal).data, "plan": PlanDetailSerializer(plan).data})


class ReplaceExerciseView(APIView):
    """Deterministic substitution from the exercise catalog. Needs no AI call."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai_edit"

    @transaction.atomic
    def post(self, request, plan_id, exercise_id):
        plan = get_plan(request.user, plan_id)
        exercise = get_object_or_404(Exercise, pk=exercise_id, workout_day__plan=plan)
        context, _ = build_context(request.user)
        entry = catalog.replacement_for(exercise, context.as_dict())
        if entry is None:
            return bad_request(
                "No suitable alternative exists for your equipment. "
                "Update your equipment or regenerate the day."
            )
        plan.day_history = (plan.day_history or []) + [
            {
                "type": "exercise_replaced",
                "day": exercise.workout_day.day_index,
                "at": timezone.now().isoformat(),
                "previous": {"name": exercise.name},
            }
        ][-20:]
        plan.save(update_fields=["day_history", "updated_at"])
        exercise.name = entry["name"]
        exercise.sets = entry["sets"]
        exercise.reps = entry.get("reps", "")
        exercise.duration_seconds = entry.get("duration")
        exercise.rest_seconds = entry.get("rest")
        exercise.instructions = entry["instructions"]
        exercise.save()
        return Response(
            {"exercise": WorkoutDaySerializer(exercise.workout_day).data, "plan": PlanDetailSerializer(plan).data}
        )


class DashboardView(APIView):
    def get(self, request):
        today = parse_date(request.query_params.get("date"))
        if today is None:
            return bad_request("Use a date in the format YYYY-MM-DD.")
        plan = active_plan(request.user)
        profile = get_profile(request.user)
        goal = active_goal(request.user)
        weekday = today.isoweekday()

        today_meals = []
        workout = None
        week = []
        if plan:
            today_meals = list(plan.meals.filter(day_index=weekday).prefetch_related("items"))
            workout = plan.workout_days.filter(day_index=weekday).prefetch_related("exercises").first()
            monday = today - timedelta(days=today.weekday())
            completions = set(
                MealCompletion.objects.filter(
                    user=request.user, completed_on__gte=monday, completed_on__lte=monday + timedelta(days=6)
                ).values_list("meal_id", flat=True)
            )
            workout_done = set(
                WorkoutCompletion.objects.filter(
                    user=request.user, completed_on__gte=monday, completed_on__lte=monday + timedelta(days=6)
                ).values_list("workout_day_id", flat=True)
            )
            for index in range(1, 8):
                day_date = monday + timedelta(days=index - 1)
                meals = list(plan.meals.filter(day_index=index))
                planned = len(meals)
                completed = len([meal for meal in meals if meal.id in completions])
                day_workout = plan.workout_days.filter(day_index=index).first()
                week.append(
                    {
                        "day_index": index,
                        "date": day_date.isoformat(),
                        "planned_meals": planned,
                        "completed_meals": completed,
                        "is_today": day_date == today,
                        "workout": day_workout.title if day_workout else None,
                        "is_rest": day_workout.is_rest if day_workout else True,
                        "workout_complete": bool(day_workout and day_workout.id in workout_done),
                    }
                )
            planned_total = sum(day["planned_meals"] for day in week)
            completed_total = sum(day["completed_meals"] for day in week)
            training_total = len([day for day in week if not day["is_rest"]])
            training_done = len([day for day in week if day["workout_complete"]])
        else:
            planned_total = completed_total = training_total = training_done = 0

        completions_today = set(
            MealCompletion.objects.filter(user=request.user, completed_on=today).values_list(
                "meal_id", flat=True
            )
        )
        workout_complete_today = bool(
            workout
            and WorkoutCompletion.objects.filter(
                user=request.user, workout_day=workout, completed_on=today
            ).exists()
        )

        entries = list(ProgressEntry.objects.filter(user=request.user).order_by("-measured_on")[:90])
        latest = entries[0] if entries else None
        trend = None
        if len(entries) >= 2:
            start = entries[-1]
            trend = round(float(latest.weight_kg) - float(start.weight_kg), 1)

        goal_summary = None
        if goal:
            target = goal.target_weight_kg or profile.target_weight_kg
            goal_summary = {
                "goal_type": goal.goal_type,
                "label": calculations.GOAL_LABELS.get(goal.goal_type, goal.goal_type),
                "target_weight_kg": float(target) if target else None,
                "start_weight_kg": float(entries[-1].weight_kg) if entries else (
                    float(profile.weight_kg) if profile.weight_kg else None
                ),
                "progress_percent": None,
            }
            start_weight = goal_summary["start_weight_kg"]
            if start_weight and target and goal_summary["target_weight_kg"]:
                span = start_weight - goal_summary["target_weight_kg"]
                current = float(latest.weight_kg) if latest else start_weight
                if abs(span) > 0.1:
                    percent = (start_weight - current) / span * 100
                    goal_summary["progress_percent"] = max(0, min(100, round(percent)))

        return Response(
            {
                "today": {
                    "date": today.isoformat(),
                    "weekday": today.strftime("%A"),
                    "meals": [
                        {**MealSerializer(meal).data, "completed": meal.id in completions_today}
                        for meal in today_meals
                    ],
                    "totals": {
                        "calories": sum(meal.calories for meal in today_meals),
                        "protein_g": sum(meal.protein_g for meal in today_meals),
                        "carbs_g": sum(meal.carbs_g for meal in today_meals),
                        "fat_g": sum(meal.fat_g for meal in today_meals),
                    },
                    "workout": (
                        {**WorkoutDaySerializer(workout).data, "completed": workout_complete_today}
                        if workout
                        else None
                    ),
                },
                "plan": PlanSummarySerializer(plan).data if plan else None,
                "goal": goal_summary,
                "profile": {
                    "weight_kg": float(profile.weight_kg) if profile.weight_kg else None,
                    "target_weight_kg": float(profile.target_weight_kg) if profile.target_weight_kg else None,
                    "height_cm": float(profile.height_cm) if profile.height_cm else None,
                },
                "weight": {
                    "latest": float(latest.weight_kg) if latest else None,
                    "latest_date": latest.measured_on.isoformat() if latest else None,
                    "trend_kg": trend,
                    "history": [
                        {
                            "date": entry.measured_on.isoformat(),
                            "weight_kg": float(entry.weight_kg),
                            "waist_cm": float(entry.waist_cm) if entry.waist_cm else None,
                        }
                        for entry in reversed(entries)
                    ],
                },
                "adherence": {
                    "meals_planned": planned_total,
                    "meals_completed": completed_total,
                    "workouts_planned": training_total,
                    "workouts_completed": training_done,
                },
                "week": week,
                "ai": ai_service.provider_status(),
            }
        )


class CompletionListView(APIView):
    """Completion marks in a date range, for the plan and workout screens."""

    def get(self, request):
        end = parse_date(request.query_params.get("end"), timezone.localdate() + timedelta(days=7))
        start = parse_date(request.query_params.get("start"), timezone.localdate() - timedelta(days=14))
        if start is None or end is None or end < start:
            return bad_request("Use dates in the format YYYY-MM-DD.")
        meals = MealCompletion.objects.filter(
            user=request.user, completed_on__gte=start, completed_on__lte=end
        ).values("meal_id", "completed_on")
        workouts = WorkoutCompletion.objects.filter(
            user=request.user, completed_on__gte=start, completed_on__lte=end
        ).values("workout_day_id", "completed_on")
        return Response(
            {
                "meals": [
                    {"meal_id": row["meal_id"], "date": row["completed_on"].isoformat()} for row in meals
                ],
                "workouts": [
                    {"workout_day_id": row["workout_day_id"], "date": row["completed_on"].isoformat()}
                    for row in workouts
                ],
            }
        )


class MealCompletionView(APIView):
    def post(self, request):
        meal_id = request.data.get("meal_id")
        meal = get_object_or_404(Meal, pk=meal_id, plan__user=request.user)
        completed_on = parse_date(request.data.get("date"))
        if completed_on is None:
            return bad_request("Use a date in the format YYYY-MM-DD.")
        if completed_on > timezone.localdate():
            return bad_request("You cannot complete a future meal.")
        completed = bool(request.data.get("completed", True))
        if completed:
            MealCompletion.objects.get_or_create(
                user=request.user, meal=meal, completed_on=completed_on
            )
        else:
            MealCompletion.objects.filter(
                user=request.user, meal=meal, completed_on=completed_on
            ).delete()
        return Response({"meal_id": meal.id, "completed": completed, "date": completed_on.isoformat()})


class WorkoutCompletionView(APIView):
    def post(self, request):
        workout_id = request.data.get("workout_day_id")
        workout = get_object_or_404(WorkoutDay, pk=workout_id, plan__user=request.user)
        completed_on = parse_date(request.data.get("date"))
        if completed_on is None:
            return bad_request("Use a date in the format YYYY-MM-DD.")
        if completed_on > timezone.localdate():
            return bad_request("You cannot complete a future workout.")
        completed = bool(request.data.get("completed", True))
        if completed:
            WorkoutCompletion.objects.get_or_create(
                user=request.user, workout_day=workout, completed_on=completed_on
            )
        else:
            WorkoutCompletion.objects.filter(
                user=request.user, workout_day=workout, completed_on=completed_on
            ).delete()
        return Response(
            {"workout_day_id": workout.id, "completed": completed, "date": completed_on.isoformat()}
        )


class ProgressView(APIView):
    def get(self, request):
        entries = ProgressEntry.objects.filter(user=request.user)
        data = ProgressEntrySerializer(entries, many=True).data
        weights = [entry.weight_kg for entry in entries]
        summary = {
            "count": len(weights),
            "latest": float(weights[0]) if weights else None,
            "earliest": float(weights[-1]) if weights else None,
            "change_kg": round(float(weights[0]) - float(weights[-1]), 1) if len(weights) > 1 else None,
        }
        if len(weights) >= 4:
            recent = [float(value) for value in weights[:4]]
            summary["weekly_average_recent"] = round(sum(recent) / len(recent), 1)
        goal = active_goal(request.user)
        if goal and weights:
            target = goal.target_weight_kg or get_profile(request.user).target_weight_kg
            summary["target_weight_kg"] = float(target) if target else None
            if target:
                span = float(weights[-1]) - float(target)
                if abs(span) > 0.1:
                    percent = (float(weights[-1]) - float(weights[0])) / span * 100
                    summary["progress_percent"] = max(0, min(100, round(percent)))
        return Response({"results": data, "summary": summary})

    @transaction.atomic
    def post(self, request):
        serializer = ProgressEntrySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        measured_on = serializer.validated_data["measured_on"]
        entry, created = ProgressEntry.objects.update_or_create(
            user=request.user,
            measured_on=measured_on,
            defaults={
                "weight_kg": serializer.validated_data["weight_kg"],
                "waist_cm": serializer.validated_data.get("waist_cm"),
                "note": serializer.validated_data.get("note", ""),
            },
        )
        newest = ProgressEntry.objects.filter(user=request.user).order_by("-measured_on").first()
        if newest and newest.pk == entry.pk:
            profile = get_profile(request.user)
            profile.weight_kg = entry.weight_kg
            if entry.waist_cm:
                profile.waist_cm = entry.waist_cm
            profile.save(update_fields=["weight_kg", "waist_cm", "updated_at"])
        return Response(
            {"entry": ProgressEntrySerializer(entry).data, "created": created},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class ProgressEntryView(APIView):
    def delete(self, request, entry_id):
        entry = get_object_or_404(ProgressEntry, pk=entry_id, user=request.user)
        entry.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


def collect_user_data(user):
    """Plan history, progress, and completions for the data export."""
    return {
        "plans": [
            PlanDetailSerializer(plan).data
            for plan in AIPlan.objects.filter(user=user).prefetch_related(
                "meals__items", "workout_days__exercises"
            )[:50]
        ],
        "progress": ProgressEntrySerializer(
            ProgressEntry.objects.filter(user=user), many=True
        ).data,
        "meal_completions": list(
            MealCompletion.objects.filter(user=user).values(
                "meal__day_index", "meal__name", "completed_on"
            )
        ),
        "workout_completions": list(
            WorkoutCompletion.objects.filter(user=user).values(
                "workout_day__title", "workout_day__day_index", "completed_on"
            )
        ),
    }
