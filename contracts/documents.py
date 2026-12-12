from pathlib import Path

from django.contrib.auth.decorators import login_required, permission_required
from django.http import FileResponse, Http404, HttpRequest
from django.urls import path
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .models import Contract


@login_required
@permission_required("contracts.view_contract", raise_exception=True)
@require_safe
@never_cache
def download_document(request: HttpRequest, filename: str) -> FileResponse:
    """Даже при известном пути выдаём только прикреплённые документы."""
    contract = Contract.objects.filter(document=f"contracts/{filename}").first()
    if not contract:
        raise Http404
    try:
        stream = contract.document.open("rb")
    except FileNotFoundError as error:
        raise Http404 from error
    preview = request.GET.get("preview") == "1" and Path(filename).suffix in {
        ".pdf",
        ".txt",
    }
    response = FileResponse(stream, as_attachment=not preview, filename=filename)
    response["Content-Security-Policy"] = "sandbox"
    return response


urlpatterns = [
    path("contracts/<str:filename>", download_document, name="document"),
]
