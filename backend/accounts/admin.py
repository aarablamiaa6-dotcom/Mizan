from django.contrib import admin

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


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("email", "first_name", "last_name", "email_verified", "is_active", "date_joined")
    search_fields = ("email", "first_name", "last_name")


admin.site.register([Profile, BodyAssessment, FitnessGoal, NutritionPreferences, TrainingPreferences])
admin.site.register([EmailVerificationToken, PasswordResetToken])
admin.site.site_header = "MIZAN Fitness administration"
