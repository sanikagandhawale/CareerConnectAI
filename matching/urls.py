from django.urls import path

from . import views
from .api import RecommendationsAPI

app_name = "matching"

urlpatterns = [
    path("recommendations/", views.recommendations, name="recommendations"),
    path("api/recommendations/", RecommendationsAPI.as_view(), name="api_recommendations"),
    path("skill-gap/", views.skill_gap, name="skill_gap"),
]