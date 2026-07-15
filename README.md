# Travel Planner API

Small Django CRUD API for managing travel projects and places.

The app lets users create travel projects, add places from the Art Institute of
Chicago API, write notes for places, and mark places as visited.

## Tech Stack

- Python
- Django
- SQLite
- requests

## Setup

Install dependencies:

```bash
uv sync
```

Apply database migrations:

```bash
uv run python manage.py migrate
```

Run the server:

```bash
uv run python manage.py runserver
```

Base URL:

```text
http://127.0.0.1:8000
```

## Docker

Build the image:

```bash
docker build -t travel-planner-api .
```

Run the container:

```bash
docker run --rm -p 8000:8000 travel-planner-api
```

The API will be available at:

```text
http://127.0.0.1:8000
```

## API Endpoints

### Projects

Create project:

```http
POST /projects/
```

Example body:

```json
{
  "name": "Chicago trip",
  "description": "Museums and food",
  "start_date": "2026-08-01"
}
```

Create project with places:

```json
{
  "name": "Chicago trip",
  "places": [
    {
      "external_id": 129884,
      "notes": "Want to visit this"
    }
  ]
}
```

List projects:

```http
GET /projects/
```

Get project:

```http
GET /projects/{project_id}/
```

Update project:

```http
PATCH /projects/{project_id}/
```

Example body:

```json
{
  "name": "Updated trip",
  "description": "New description",
  "start_date": "2026-09-01"
}
```

Delete project:

```http
DELETE /projects/{project_id}/
```

A project cannot be deleted if any of its places are already marked as visited.

### Places

Add place to project:

```http
POST /projects/{project_id}/places/
```

Example body:

```json
{
  "external_id": 129884,
  "notes": "Want to visit this"
}
```

List project places:

```http
GET /projects/{project_id}/places/
```

Get one project place:

```http
GET /projects/{project_id}/places/{place_id}/
```

Update place:

```http
PATCH /projects/{project_id}/places/{place_id}/
```

Example body:

```json
{
  "notes": "Visited in the morning",
  "visited": true
}
```

## Main Rules

- Project name is required.
- Project can have maximum 10 places.
- Same external place cannot be added twice to the same project.
- Place is checked through the Art Institute of Chicago API before saving.
- When all places are visited, project becomes completed.
- Project with visited places cannot be deleted.

## External API

The app validates places with Art Institute of Chicago API:

```text
GET https://api.artic.edu/api/v1/artworks/{external_id}
```

Some IDs for testing:

```text
129884
16568
27992
```

## Postman

Postman collection is included in:

```text
postman_collection.json
```

Import it into Postman and use the local server URL:

```text
http://127.0.0.1:8000
```
