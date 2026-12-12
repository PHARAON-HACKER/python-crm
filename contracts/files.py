from __future__ import annotations

from pathlib import Path
from uuid import uuid4
from zipfile import BadZipFile, ZipFile

from django.core.exceptions import ValidationError
from django.core.files.base import File
from django.db.models import Model

MAX_SIZE = 10 * 1024 * 1024


def document_path(_instance: Model, filename: str) -> str:
    """Убираем исходное имя, чтобы замена не перезаписывала старый документ."""
    return f"contracts/{uuid4().hex}{Path(filename).suffix.lower()}"


def validate_document(document: File[bytes]) -> None:
    """Проверяем размер, расширение и базовые признаки формата без распаковки."""
    if not document.size or document.size > MAX_SIZE:
        raise ValidationError("Документ должен быть непустым и не больше 10 МиБ.")
    suffix = Path(document.name or "").suffix.lower()
    was_closed = document.closed
    try:
        document.open("rb")
        if suffix == ".pdf" and document.read(5) == b"%PDF-":
            return
        if suffix == ".docx":
            with ZipFile(document) as archive:
                if {"word/document.xml", "[Content_Types].xml"} <= set(
                    archive.namelist()
                ):
                    return
        if suffix == ".txt" and "\0" not in document.read().decode("utf-8"):
            return
    except (BadZipFile, UnicodeDecodeError) as error:
        raise ValidationError("Не удалось прочитать документ.") from error
    finally:
        if was_closed:
            document.close()
        else:
            document.seek(0)
    raise ValidationError("Допустимы только документы PDF, DOCX или TXT в UTF-8.")
