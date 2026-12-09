from django.urls import path

from . import views

urlpatterns = [
    path("dashboard/", views.DashboardView.as_view()),
    path("plans/", views.PlanListView.as_view()),
    path("plans/generate/", views.GeneratePlanView.as_view()),
    path("plans/active/", views.ActivePlanView.as_view()),
    path("plans/<int:plan_id>/", views.PlanDetailView.as_view()),
    path("plans/<int:plan_id>/activate/", views.ActivatePlanView.as_view()),
    path("plans/<int:plan_id>/delete/", views.DeletePlanView.as_view()),
    path("plans/<int:plan_id>/days/<int:day>/regenerate/", views.RegenerateDayView.as_view()),
    path("plans/<int:plan_id>/meals/<int:meal_id>/replace/", views.ReplaceMealView.as_view()),
    path("plans/<int:plan_id>/exercises/<int:exercise_id>/replace/", views.ReplaceExerciseView.as_view()),
    path("completions/", views.CompletionListView.as_view()),
    path("completions/meal/", views.MealCompletionView.as_view()),
    path("completions/workout/", views.WorkoutCompletionView.as_view()),
    path("progress/", views.ProgressView.as_view()),
    path("progress/<int:entry_id>/", views.ProgressEntryView.as_view()),
]
