from django.conf import settings
from django.http import HttpRequest, HttpResponseRedirect, JsonResponse
from django.views.decorators.http import require_GET


@require_GET
def liveness(request: HttpRequest) -> JsonResponse:
    """Report process liveness without database access or configuration disclosure."""
    return JsonResponse({"status": "ok"})


def home(request: HttpRequest) -> JsonResponse | HttpResponseRedirect:
    return HttpResponseRedirect("/demo" if settings.PUBLIC_DEMO else "/accounts/workspaces")
