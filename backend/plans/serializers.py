from rest_framework import serializers

from .models import AIPlan, Exercise, Meal, MealItem, ProgressEntry, WorkoutDay


class MealItemSerializer(serializers.ModelSerializer):
    quantity = serializers.FloatField(read_only=True)

    class Meta:
        model = MealItem
        fields = ("id", "name", "quantity", "unit", "note")


class MealSerializer(serializers.ModelSerializer):
    items = MealItemSerializer(many=True, read_only=True)
    total_day = serializers.SerializerMethodField()

    class Meta:
        model = Meal
        fields = (
            "id", "day_index", "slot", "label", "name", "calories", "protein_g", "carbs_g",
            "fat_g", "prep_minutes", "notes", "substitutions", "items", "total_day",
        )

    def get_total_day(self, obj):
        return None


class ExerciseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Exercise
        fields = (
            "id", "name", "sets", "reps", "duration_seconds", "rest_seconds", "instructions",
        )


class WorkoutDaySerializer(serializers.ModelSerializer):
    exercises = ExerciseSerializer(many=True, read_only=True)

    class Meta:
        model = WorkoutDay
        fields = ("id", "day_index", "is_rest", "title", "focus", "duration_minutes", "notes", "exercises")


class PlanSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = AIPlan
        fields = (
            "id", "version", "status", "goal_type", "goal_label", "calorie_target", "week_start",
            "summary", "targets", "provider_model", "created_at",
        )


class PlanDetailSerializer(PlanSummarySerializer):
    days = serializers.SerializerMethodField()

    class Meta(PlanSummarySerializer.Meta):
        fields = PlanSummarySerializer.Meta.fields + (
            "notes", "shopping_list", "substitutions", "day_history", "updated_at", "days",
        )

    def get_days(self, obj):
        meals_by_day = {}
        for meal in obj.meals.all():
            meals_by_day.setdefault(meal.day_index, []).append(MealSerializer(meal).data)
        workouts = {day.day_index: day for day in obj.workout_days.all()}
        labels = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        days = []
        for index in range(1, 8):
            meals = meals_by_day.get(index, [])
            totals = {
                "calories": sum(meal["calories"] for meal in meals),
                "protein_g": sum(meal["protein_g"] for meal in meals),
                "carbs_g": sum(meal["carbs_g"] for meal in meals),
                "fat_g": sum(meal["fat_g"] for meal in meals),
            }
            workout = workouts.get(index)
            days.append(
                {
                    "day_index": index,
                    "weekday": labels[index - 1],
                    "meals": meals,
                    "totals": totals,
                    "workout": WorkoutDaySerializer(workout).data if workout else None,
                }
            )
        return days


class ProgressEntrySerializer(serializers.ModelSerializer):
    weight_kg = serializers.FloatField()
    waist_cm = serializers.FloatField(required=False, allow_null=True)

    class Meta:
        model = ProgressEntry
        fields = ("id", "measured_on", "weight_kg", "waist_cm", "note", "created_at")
        read_only_fields = ("id", "created_at")

    def validate_weight_kg(self, value):
        if not (30 <= float(value) <= 300):
            raise serializers.ValidationError("Enter a weight between 30 and 300 kg.")
        return value

    def validate_waist_cm(self, value):
        if value is not None and not (40 <= float(value) <= 200):
            raise serializers.ValidationError("Enter a waist measurement between 40 and 200 cm.")
        return value

    def validate_note(self, value):
        return (value or "")[:300]

    def validate_measured_on(self, value):
        from datetime import date

        if value > date.today():
            raise serializers.ValidationError("You cannot log a measurement in the future.")
        return value
