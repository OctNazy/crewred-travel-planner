import json
from datetime import date

import requests
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import ProjectPlace, TravelProject


def project_to_dict(project):
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "start_date": project.start_date.isoformat() if project.start_date else None,
        "completed": project.completed,
        "created_at": project.created_at.isoformat(),
    }


def place_to_dict(place):
    return {
        "id": place.id,
        "project_id": place.project_id,
        "external_id": place.external_id,
        "title": place.title,
        "notes": place.notes,
        "visited": place.visited,
        "created_at": place.created_at.isoformat(),
    }


def update_project_completed(project):
    has_places = project.places.exists()
    has_unvisited_places = project.places.filter(visited=False).exists()
    project.completed = has_places and not has_unvisited_places
    project.save(update_fields=["completed"])


def get_external_id(data):
    external_id = data.get("external_id")

    if external_id is None:
        return None, "external_id is required"

    try:
        external_id = int(external_id)
    except (TypeError, ValueError):
        return None, "external_id must be a number"

    if external_id <= 0:
        return None, "external_id must be positive"

    return external_id, None


def fetch_artwork(external_id):
    url = f"https://api.artic.edu/api/v1/artworks/{external_id}"

    try:
        response = requests.get(url, timeout=5)
    except requests.RequestException:
        return None, "Art Institute API is not available"

    if response.status_code == 404:
        return None, "Place was not found in Art Institute API"

    if response.status_code != 200:
        return None, "Art Institute API returned an error"

    data = response.json().get("data")
    if not data:
        return None, "Place was not found in Art Institute API"

    return {
        "external_id": data["id"],
        "title": data.get("title") or "Untitled artwork",
    }, None


def create_place(project, data):
    external_id, error = get_external_id(data)
    if error:
        return None, error

    if project.places.count() >= 10:
        return None, "Project cannot have more than 10 places"

    if project.places.filter(external_id=external_id).exists():
        return None, "This place is already added to the project"

    artwork, error = fetch_artwork(external_id)
    if error:
        return None, error

    place = ProjectPlace.objects.create(
        project=project,
        external_id=artwork["external_id"],
        title=artwork["title"],
        notes=data.get("notes", ""),
    )
    update_project_completed(project)
    return place, None


def get_json_body(request):
    try:
        return json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return None
    

def parse_start_date(value):
    if not value:
        return None

    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError("start_date must be in YYYY-MM-DD format")


@csrf_exempt
@require_http_methods(["GET", "POST"])
def projects_view(request):
    if request.method == "GET":
        projects = TravelProject.objects.order_by("-created_at")
        return JsonResponse(
            {"results": [project_to_dict(project) for project in projects]}
        )

    data = get_json_body(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)

    name = data.get("name", "").strip()
    if not name:
        return JsonResponse({"error": "name is required"}, status=400)

    try:
        start_date = parse_start_date(data.get("start_date"))
    except ValueError as error:
        return JsonResponse({"error": str(error)}, status=400)

    project = TravelProject.objects.create(
        name=name,
        description=data.get("description", ""),
        start_date=start_date,
    )

    places_data = data.get("places", [])
    if places_data:
        if not isinstance(places_data, list):
            project.delete()
            return JsonResponse({"error": "places must be a list"}, status=400)

        if len(places_data) > 10:
            project.delete()
            return JsonResponse({"error": "Project cannot have more than 10 places"}, status=400)

        for place_data in places_data:
            place, error = create_place(project, place_data)
            if error:
                project.delete()
                return JsonResponse({"error": error}, status=400)

    return JsonResponse(project_to_dict(project), status=201)


@csrf_exempt
@require_http_methods(["GET", "PATCH", "DELETE"])
def project_detail_view(request, project_id):
    project = get_object_or_404(TravelProject, id=project_id)

    if request.method == "GET":
        return JsonResponse(project_to_dict(project))


    if request.method == "PATCH":
        data = get_json_body(request)
        
        if data is None:
            return JsonResponse({"error": "Invalid JSON body"}, status=400)

        if "name" in data:
            name = data.get("name", "").strip()
            if not name:
                return JsonResponse({"error": "name cannot be empty"}, status=400)
            project.name = name

        if "description" in data:
            project.description = data.get("description", "")

        if "start_date" in data:
            try:
                project.start_date = parse_start_date(data.get("start_date"))
            except ValueError as error:
                return JsonResponse({"error": str(error)}, status=400)

        project.save()
        
        return JsonResponse(project_to_dict(project))

    if project.places.filter(visited=True).exists():
        return JsonResponse(
            {"error": "Project can't be deleted becase it has visited places"},
            status=409,
        )

    project.delete()
    return HttpResponse(status=204)


@csrf_exempt
@require_http_methods(["GET", "POST"])
def project_places_view(request, project_id):
    project = get_object_or_404(TravelProject, id=project_id)

    if request.method == "GET":
        places = project.places.order_by("id")
        return JsonResponse({"results": [place_to_dict(place) for place in places]})

    data = get_json_body(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)

    place, error = create_place(project, data)
    if error:
        return JsonResponse({"error": error}, status=400)

    return JsonResponse(place_to_dict(place), status=201)


@csrf_exempt
@require_http_methods(["GET", "PATCH"])
def project_place_detail_view(request, project_id, place_id):
    project = get_object_or_404(TravelProject, id=project_id)
    place = get_object_or_404(ProjectPlace, id=place_id, project=project)

    if request.method == "GET":
        return JsonResponse(place_to_dict(place))

    data = get_json_body(request)
    if data is None:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)

    if "notes" in data:
        place.notes = data.get("notes", "")

    if "visited" in data:
        if not isinstance(data["visited"], bool):
            return JsonResponse({"error": "visited must be true or false"}, status=400)
        place.visited = data["visited"]

    place.save()
    update_project_completed(project)

    return JsonResponse(place_to_dict(place))
