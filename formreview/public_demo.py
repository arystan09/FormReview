import re
from collections.abc import Callable

from django.conf import settings
from django.http import HttpRequest, HttpResponse, JsonResponse

PUBLIC_PATH = re.compile(r"/(?:demo(?:/[a-z0-9-]+)?|health/(?:live|ready))/?\Z")


class PublicDemoBoundary:
    """Deny before session/auth processing, including login/admin and alternate verbs."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if settings.PUBLIC_DEMO:
            if request.method not in {"GET", "HEAD"}:
                return JsonResponse({"error": "public_demo_read_only"}, status=403)
            if request.path != "/" and not PUBLIC_PATH.fullmatch(request.path):
                return JsonResponse({"error": "public_demo_snapshot_only"}, status=403)
        return self.get_response(request)
