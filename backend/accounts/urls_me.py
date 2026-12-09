from django.urls import path

from . import views

urlpatterns = [
    path("profile/", views.ProfileView.as_view()),
    path("goal/", views.GoalView.as_view()),
    path("nutrition-preferences/", views.NutritionPreferencesView.as_view()),
    path("training-preferences/", views.TrainingPreferencesView.as_view()),
    path("estimates/", views.EstimatesView.as_view()),
    path("ai-status/", views.AiStatusView.as_view()),
    path("export/", views.ExportView.as_view()),
    path("delete/", views.AccountDeleteView.as_view()),
]
