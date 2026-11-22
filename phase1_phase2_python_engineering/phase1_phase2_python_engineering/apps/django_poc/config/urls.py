from django.urls import path

from analyzer import views

urlpatterns = [
    path("", views.home, name="home"),
    path("analyze/", views.analyze_form, name="analyze"),
    path("api/analyze/", views.analyze_api, name="analyze_api"),
    path("health/", views.health, name="health"),
]
