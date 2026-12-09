from django.contrib import admin

from .models import (
    AIPlan,
    Exercise,
    Meal,
    MealCompletion,
    MealItem,
    ProgressEntry,
    WorkoutCompletion,
    WorkoutDay,
)


class MealItemInline(admin.TabularInline):
    model = MealItem
    extra = 0


@admin.register(AIPlan)
class AIPlanAdmin(admin.ModelAdmin):
    list_display = ("user", "version", "status", "goal_type", "calorie_target", "created_at")
    list_filter = ("status", "goal_type")
    search_fields = ("user__email",)


@admin.register(Meal)
class MealAdmin(admin.ModelAdmin):
    list_display = ("name", "plan", "day_index", "slot", "calories")
    list_filter = ("slot",)
    inlines = [MealItemInline]


admin.site.register([WorkoutDay, Exercise, ProgressEntry, MealCompletion, WorkoutCompletion])
