from django.urls import path

from . import views

urlpatterns = [
    path("health", views.HealthView.as_view(), name="health"),
    path("health/sql", views.SqlHealthView.as_view(), name="health-sql"),
    path("health/tecit", views.TecitHealthView.as_view(), name="health-tecit"),
]
