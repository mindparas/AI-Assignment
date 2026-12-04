"""Django POC views: HTML form plus a JSON API endpoint."""

import json

from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from universal_file_engine.text_analysis import analyze_text


@require_GET
def home(request: HttpRequest) -> HttpResponse:
    return render(request, "analyzer/home.html")


@require_POST
def analyze_form(request: HttpRequest) -> HttpResponse:
    result = analyze_text(request.POST.get("text", ""))
    return render(request, "analyzer/result.html", {"result": json.dumps(result, indent=2)})


@csrf_exempt  # Local POC endpoint for non-cookie JSON clients; add auth/CSRF before production use.
@require_POST
def analyze_api(request: HttpRequest) -> JsonResponse:
    try:
        payload = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Request body must be valid JSON"}, status=400)
    text = payload.get("text", "") if isinstance(payload, dict) else ""
    if not isinstance(text, str) or not text.strip():
        return JsonResponse({"error": "A non-empty 'text' string is required"}, status=400)
    return JsonResponse(analyze_text(text))


@require_GET
def health(request: HttpRequest) -> JsonResponse:
    return JsonResponse({"status": "ok"})
