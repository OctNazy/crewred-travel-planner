from django.urls import path

from . import views

urlpatterns = [
    path("projects/", views.projects_view),
    path("projects/<int:project_id>/", views.project_detail_view),
    path("projects/<int:project_id>/places/", views.project_places_view),
    path("projects/<int:project_id>/places/<int:place_id>/", views.project_place_detail_view),
]