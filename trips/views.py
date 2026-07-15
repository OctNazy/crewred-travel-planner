from django.shortcuts import get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import TravelProject

import json
from datetime import date


def project_to_dict(project):
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "start_date": project.start_date.isoformat() if project.start_date else None,
        "completed": project.completed,
        "created_at": project.created_at.isoformat(),
    }
    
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
    name = data.get("name", "").strip()
    
    if data is None:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)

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