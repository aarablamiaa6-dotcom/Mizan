"""Provider-agnostic AI service.

The owner supplies AI_API_KEY, AI_BASE_URL, and AI_MODEL as environment
variables. The request uses the OpenAI-compatible chat/completions shape.
No key, base URL, or model is invented here, and no secret is logged or
returned to the browser.
"""
import json
import logging
import re
from datetime import date, timedelta
from urllib.parse import urlparse

import requests
from django.conf import settings
from django.db import transaction

from . import validation
from .models import AIPlan, Exercise, Meal, MealItem, WorkoutDay

logger = logging.getLogger("mizan.ai")


class AIError(Exception):
    status = 502
    message = "The AI provider could not complete the request."

    def __init__(self, message=None, errors=None):
        super().__init__(message or self.message)
        if message:
            self.message = message
        self.errors = errors or []

    def as_payload(self):
        return {"error": {"status": self.status, "message": self.message, "details": self.errors}}


class AIConfigurationError(AIError):
    status = 503
    message = (
        "AI plan generation is not configured yet. The owner must set AI_API_KEY, "
        "AI_BASE_URL, and AI_MODEL on the server."
    )


class AIRequestError(AIError):
    status = 502
    message = "The AI provider did not respond with a usable result. Please try again."


class AIValidationError(AIError):
    status = 502
    message = "The AI response did not pass safety checks, so it was not saved."


def provider_status():
    configured = bool(settings.AI_API_KEY and settings.AI_BASE_URL and settings.AI_MODEL)
    host = ""
    if settings.AI_BASE_URL:
        host = urlparse(settings.AI_BASE_URL).netloc or settings.AI_BASE_URL
    return {
        "configured": configured,
        "model": settings.AI_MODEL or None,
        "host": host or None,
        "message": (
            None
            if configured
            else "Plan generation needs an AI provider. Set AI_API_KEY, AI_BASE_URL, "
            "and AI_MODEL in the server environment."
        ),
    }


SYSTEM_PROMPT = """You are MIZAN, a careful nutrition and training planner.
Return ONE JSON object only. No markdown, no code fences, no comments.

Hard rules:
1. Seven day objects, day numbers 1 to 7. Day 1 is Monday.
2. Each day contains exactly the requested meal slots and the requested number of
   snacks, no more and no fewer. A snack uses the slot "snack".
3. Never include an allergen, an avoided food, or a food banned by the dietary pattern.
4. Keep each day's calories within 10% of the calorie target. Macros must add up
   (protein*4 + carbs*4 + fat*9) to the meal calories.
5. Give a workout on each selected training day and a rest day on every other day.
   Workouts must fit the equipment, experience, location, and chosen duration.
6. Instructions must be simple and safe. No extreme diets, no fasting unless the
   user asked for it, no supplements or medication advice, no medical claims.
7. Use realistic ingredient amounts in grams or household units, and simple language.

Required shape:
{"summary": "one short paragraph",
 "days": [{"day": 1,
   "meals": [{"slot": "breakfast", "name": "string", "calories": 400,
              "protein_g": 25, "carbs_g": 40, "fat_g": 12, "prep_minutes": 10,
              "items": [{"name": "Oats", "quantity": 60, "unit": "g"}],
              "notes": "short tip", "substitutions": ["one swap"]}],
   "workout": {"is_rest": false, "title": "string", "focus": "string",
               "duration_minutes": 30,
               "exercises": [{"name": "string", "sets": 3, "reps": "10-12",
                              "duration_seconds": null, "rest_seconds": 60,
                              "instructions": "string"}]}}],
 "shopping_list": [{"item": "Oats", "quantity": "500 g"}],
 "notes": ["short practical note"],
 "substitutions": ["short practical swap"]}
For a rest day use {"is_rest": true, "title": "Rest and recover", "exercises": []}."""


def _endpoint(base_url: str) -> str:
    base = base_url.rstrip("/")
    if base.endswith("/chat/completions"):
        return base
    return f"{base}/chat/completions"


def _call_provider(messages):
    if not (settings.AI_API_KEY and settings.AI_BASE_URL and settings.AI_MODEL):
        raise AIConfigurationError()
    payload = {
        "model": settings.AI_MODEL,
        "messages": messages,
        "temperature": settings.AI_TEMPERATURE,
        "stream": False,
        "response_format": {"type": "json_object"},
    }
    try:
        response = requests.post(
            _endpoint(settings.AI_BASE_URL),
            headers={
                "Authorization": f"Bearer {settings.AI_API_KEY}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=settings.AI_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        logger.warning("AI request failed: %s", exc.__class__.__name__)
        raise AIRequestError("The AI provider could not be reached. Please try again.") from exc

    if response.status_code >= 400:
        logger.warning("AI provider returned HTTP %s", response.status_code)
        raise AIRequestError(
            f"The AI provider returned an error (HTTP {response.status_code}). "
            "Check the provider settings, then try again."
        )
    try:
        body = response.json()
        content = body["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise AIRequestError("The AI provider returned an unexpected response shape.") from exc
    if isinstance(content, list):
        content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
    if not isinstance(content, str) or not content.strip():
        raise AIRequestError("The AI provider returned an empty answer.")
    return content


def _extract_json(text: str):
    cleaned = text.strip()
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, re.DOTALL)
    if fence:
        cleaned = fence.group(1)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start != -1 and end > start:
            try:
                return json.loads(cleaned[start : end + 1])
            except json.JSONDecodeError:
                pass
    raise AIRequestError("The AI response is not valid JSON.")


def _week_context_message(context):
    return json.dumps(
        {
            "goal": context.goal_label,
            "calorie_target_kcal": context.calorie_target,
            "macro_targets_g": context.macros,
            "meal_slots": context.meal_slots,
            "snacks_per_day": context.snacks_per_day,
            "dietary_pattern": context.dietary_pattern,
            "allergies": context.allergies,
            "avoid_foods": context.dislikes,
            "favourite_foods": context.favorites,
            "cuisines": context.cuisines or ["any"],
            "budget": context.budget or "not specified",
            "max_cooking_minutes": context.cooking_minutes,
            "cooking_skill": context.cooking_skill,
            "meal_prep": context.meal_prep,
            "fasting_schedule": context.fasting,
            "training_days": context.training_days,
            "training_day_count": context.training_day_count,
            "training_location": context.location,
            "equipment": context.equipment,
            "experience": context.experience,
            "session_minutes": context.duration_minutes,
            "training_types": context.training_types,
            "body_weight_kg": context.weight_kg,
            "note": (
                "Do not add calorie restriction. The user flagged a health concern."
                if context.high_risk
                else "Use the calorie target as given."
            ),
        },
        ensure_ascii=False,
    )


def _pick_week(data):
    if not isinstance(data, dict):
        raise AIValidationError(errors=["The AI response is not a JSON object."])
    return data


def _pick_day(day_index):
    def pick(data):
        day = data.get("day") if isinstance(data, dict) else None
        if not isinstance(day, dict):
            day = data
        if not isinstance(day, dict):
            raise AIValidationError(errors=["The AI response did not contain a day object."])
        day["day"] = day_index
        return day

    return pick


def _pick_meal(slot):
    def pick(data):
        meal = data.get("meal") if isinstance(data, dict) else None
        if not isinstance(meal, dict):
            meal = data
        if not isinstance(meal, dict):
            raise AIValidationError(errors=["The AI response did not contain a meal object."])
        meal["slot"] = slot
        return meal

    return pick


def _generate_validated(messages, pick, validate, retry_intro, max_errors):
    """Call the provider, validate the answer, retry once with the errors, then fail."""
    content = _call_provider(messages)
    item = pick(_extract_json(content))
    errors = validate(item)
    if errors:
        logger.info("AI answer rejected with %s validation errors; retrying once", len(errors))
        corrected = messages + [
            {"role": "assistant", "content": content},
            {"role": "user", "content": retry_intro + "\n- " + "\n- ".join(errors[:max_errors])},
        ]
        content = _call_provider(corrected)
        item = pick(_extract_json(content))
        errors = validate(item)
        if errors:
            raise AIValidationError(errors=errors)
    return item


def generate_week(context):
    """Return a validated plan dict, or raise one of the AI errors."""
    return _generate_validated(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": "Build the 7-day meal and workout plan from this data:\n"
                + _week_context_message(context),
            },
        ],
        _pick_week,
        lambda data: validation.validate_week(data, context),
        "Your answer failed validation. Correct every point below and return the complete "
        "corrected JSON object only.",
        25,
    )


def generate_day(context, day_index, existing_day):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Recreate only day {day_index} of the week (keep the same meal slots, snack "
                f"count, targets, restrictions, and workout frequency) as a single JSON object "
                f'of the form {{"day": {{...}}}}.\nData:\n'
                + _week_context_message(context)
                + "\nCurrent day to replace:\n"
                + json.dumps(existing_day, ensure_ascii=False)[:4000]
            ),
        },
    ]
    return _generate_validated(
        messages,
        _pick_day(day_index),
        lambda day: validation.validate_day(day, context, day_index),
        'Correct these validation problems and return the corrected JSON object {"day": {...}} only:',
        20,
    )


def generate_meal(context, slot, reference, meal_label):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Replace one {meal_label} meal (slot '{slot}') with a different meal that keeps "
                f"about {reference.calories} kcal and the same restrictions. Return a single "
                'JSON object: {"meal": {...}}.\nData:\n'
                + _week_context_message(context)
                + "\nMeal being replaced:\n"
                + json.dumps(
                    {
                        "name": reference.name,
                        "calories": reference.calories,
                        "protein_g": reference.protein_g,
                        "carbs_g": reference.carbs_g,
                        "fat_g": reference.fat_g,
                    }
                )
            ),
        },
    ]
    return _generate_validated(
        messages,
        _pick_meal(slot),
        lambda meal: validation.validate_meal_replacement(meal, context, slot, reference.calories),
        'Correct these problems and return {"meal": {...}} only:',
        15,
    )


# --- persistence -------------------------------------------------------


def _clean_items(meal):
    items = []
    for index, item in enumerate(meal.get("items") or []):
        if isinstance(item, dict):
            name = str(item.get("name") or "").strip()[:120]
            quantity = item.get("quantity")
            try:
                quantity = float(str(quantity).replace("g", "").strip()) if quantity not in (None, "") else None
            except (TypeError, ValueError):
                quantity = None
            items.append(
                MealItem(
                    name=name,
                    quantity=quantity,
                    unit=str(item.get("unit") or "")[:20],
                    note=str(item.get("note") or "")[:160],
                    order_index=index,
                )
            )
        elif isinstance(item, str) and item.strip():
            items.append(MealItem(name=item.strip()[:120], order_index=index))
    return items


def _int(value, default=0):
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return default


def save_week(user, data, context, estimate, activate=True):
    """Store a validated week as a new plan version. Old plans stay for history."""
    with transaction.atomic():
        last = AIPlan.objects.filter(user=user).order_by("-version").first()
        version = (last.version + 1) if last else 1
        if activate:
            AIPlan.objects.filter(user=user, status="active").update(status="archived")
        today = date.today()
        monday = today - timedelta(days=today.weekday())
        plan = AIPlan.objects.create(
            user=user,
            version=version,
            status="active" if activate else "archived",
            goal_type=context.goal_type,
            goal_label=context.goal_label,
            calorie_target=context.calorie_target,
            targets=estimate.as_dict(),
            week_start=monday,
            summary=str(data.get("summary") or "")[:2000],
            notes=[str(note)[:300] for note in (data.get("notes") or [])][:12],
            shopping_list=_clean_shopping(data.get("shopping_list")),
            substitutions=[str(item)[:200] for item in (data.get("substitutions") or [])][:12],
            provider_model=settings.AI_MODEL,
        )
        for day in data["days"]:
            save_day(plan, day)
        return plan


def _clean_shopping(raw):
    cleaned = []
    for entry in raw or []:
        if isinstance(entry, dict):
            item = str(entry.get("item") or entry.get("name") or "").strip()
            quantity = str(entry.get("quantity") or "").strip()
            if item:
                cleaned.append({"item": item[:120], "quantity": quantity[:40]})
        elif isinstance(entry, str) and entry.strip():
            cleaned.append({"item": entry.strip()[:120], "quantity": ""})
    return cleaned[:80]


def save_day(plan, day):
    """Create or replace the meals and workout for one day index."""
    index = int(day["day"])
    plan.meals.filter(day_index=index).delete()
    WorkoutDay.objects.filter(plan=plan, day_index=index).delete()

    order = {"breakfast": 0, "snack": 1, "lunch": 2, "dinner": 4}
    snack_seen = 0
    for meal in day.get("meals") or []:
        slot = str(meal.get("slot") or "").lower()
        if slot == "snack":
            snack_seen += 1
            order_index = 1 + snack_seen
            label = f"Snack {snack_seen}"
        else:
            order_index = order.get(slot, 5)
            label = slot.title()
        meal_row = Meal.objects.create(
            plan=plan,
            day_index=index,
            slot=slot,
            label=label[:60],
            name=str(meal.get("name") or "Meal")[:160],
            calories=max(0, _int(meal.get("calories"))),
            protein_g=max(0, _int(meal.get("protein_g"))),
            carbs_g=max(0, _int(meal.get("carbs_g"))),
            fat_g=max(0, _int(meal.get("fat_g"))),
            prep_minutes=_int(meal.get("prep_minutes"), None) if meal.get("prep_minutes") else None,
            notes=str(meal.get("notes") or "")[:400],
            substitutions=[str(item)[:160] for item in (meal.get("substitutions") or [])][:8],
            order_index=order_index,
        )
        for item in _clean_items(meal):
            item.meal = meal_row
            item.save()

    workout = day.get("workout") or {}
    is_rest = bool(workout.get("is_rest"))
    workout_day = WorkoutDay.objects.create(
        plan=plan,
        day_index=index,
        is_rest=is_rest,
        title=str(workout.get("title") or ("Rest and recover" if is_rest else "Training day"))[:120],
        focus=str(workout.get("focus") or "")[:60],
        duration_minutes=None if is_rest else _int(workout.get("duration_minutes"), None),
        notes=str(workout.get("notes") or "")[:400],
    )
    if not is_rest:
        for position, exercise in enumerate(workout.get("exercises") or []):
            Exercise.objects.create(
                workout_day=workout_day,
                name=str(exercise.get("name") or "Exercise")[:120],
                sets=_int(exercise.get("sets"), None) if exercise.get("sets") else None,
                reps=str(exercise.get("reps") or "")[:32],
                duration_seconds=_int(exercise.get("duration_seconds"), None)
                if exercise.get("duration_seconds")
                else None,
                rest_seconds=_int(exercise.get("rest_seconds"), None)
                if exercise.get("rest_seconds") is not None
                else None,
                instructions=str(exercise.get("instructions") or "")[:600],
                order_index=position,
            )
    return workout_day


def save_replacement_meal(plan, meal, data):
    """Replace an existing meal in place and keep a trace in the plan history."""
    meal.name = str(data.get("name") or meal.name)[:160]
    meal.calories = max(0, _int(data.get("calories")))
    meal.protein_g = max(0, _int(data.get("protein_g")))
    meal.carbs_g = max(0, _int(data.get("carbs_g")))
    meal.fat_g = max(0, _int(data.get("fat_g")))
    meal.prep_minutes = _int(data.get("prep_minutes"), None) if data.get("prep_minutes") else None
    meal.notes = str(data.get("notes") or "")[:400]
    meal.substitutions = [str(item)[:160] for item in (data.get("substitutions") or [])][:8]
    meal.save()
    meal.items.all().delete()
    for item in _clean_items(data):
        item.meal = meal
        item.save()
