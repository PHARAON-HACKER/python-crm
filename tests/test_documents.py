from io import BytesIO
from pathlib import Path
from typing import Any
from zipfile import ZipFile

import pytest
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.http import FileResponse
from django.test import Client
from django.utils.datastructures import MultiValueDict

from contracts.files import MAX_SIZE
from contracts.forms import ContractForm
from contracts.models import Contract
from products.models import Product

from .conftest import contract_data, employee

pytestmark = pytest.mark.django_db


def test_private_download_and_preview(manager: Client, contract: Contract) -> None:
    url = contract.document.url
    anonymous = Client()
    assert anonymous.get(url).status_code == 302
    anonymous.force_login(employee("Оператор"))
    assert anonymous.get(url).status_code == 403
    assert anonymous.get(url + "?preview=1").status_code == 403
    assert manager.get("/media/" + contract.document.name).status_code == 404
    assert manager.get("/documents/contracts/missing.txt").status_code == 404
    download = manager.get(url)
    assert isinstance(download, FileResponse)
    assert "attachment" in download["Content-Disposition"]
    assert "no-store" in download["Cache-Control"]
    assert b"".join(download.streaming_content) == b"private"
    preview = manager.get(url + "?preview=1")
    assert isinstance(preview, FileResponse)
    assert "inline" in preview["Content-Disposition"]
    assert b"".join(preview.streaming_content) == b"private"


@pytest.mark.django_db(transaction=True)
def test_upload_replace_and_cleanup(client: Client, product: Product) -> None:
    user = employee("Менеджер")
    user.user_permissions.add(Permission.objects.get(codename="delete_contract"))
    client.force_login(user)
    data = contract_data(product)
    assert client.post("/contracts/new/", data).context["form"].has_error("document")
    assert (
        client.post(
            "/contracts/new/",
            {**data, "document": SimpleUploadedFile("first.txt", b"old")},
        )["Location"]
        == "/contracts/"
    )
    contract = Contract.objects.get()
    old = Path(contract.document.path)
    assert old.read_bytes() == b"old"
    root = f"/contracts/{contract.pk}/"
    assert contract.name in client.get(root).content.decode()
    assert contract.name in client.get("/contracts/").content.decode()
    assert client.post(root + "edit/", data).status_code == 302
    contract.refresh_from_db()
    assert Path(contract.document.path) == old
    assert (
        client.post(
            root + "edit/", {**data, "document": SimpleUploadedFile("new.txt", b"new")}
        ).status_code
        == 302
    )
    contract.refresh_from_db()
    new = Path(contract.document.path)
    assert new.read_bytes() == b"new" and not old.exists()
    assert client.post(root + "delete/").status_code == 302
    assert not new.exists()


@pytest.mark.django_db(transaction=True)
def test_shared_file_last_reference_and_rollback(contract: Contract) -> None:
    path = Path(contract.document.path)
    second = Contract.objects.create(
        **{**contract_data(contract.product, "Общий"), "product": contract.product},
        document=contract.document.name,
    )
    contract.delete()
    assert path.exists()
    with transaction.atomic():
        second.delete()
        transaction.set_rollback(True)
    assert path.exists()
    Contract.objects.get().delete()
    assert not path.exists()


def test_document_types_size_and_contract_dates(product: Product) -> None:
    data: dict[str, Any] = contract_data(product)
    for name, payload in (
        ("virus.exe", b"file"),
        ("x.pdf", b"text"),
        ("x.docx", b"broken"),
        ("x.txt", b"\x00"),
        ("x.txt", b"z" * (MAX_SIZE + 1)),
    ):
        form = ContractForm(
            data, MultiValueDict({"document": [SimpleUploadedFile(name, payload)]})
        )
        assert form.has_error("document")
    archive = BytesIO()
    with ZipFile(archive, "w") as doc:
        doc.writestr("word/document.xml", "<document/>")
        doc.writestr("[Content_Types].xml", "<Types/>")
    for name, payload in (
        ("x.docx", archive.getvalue()),
        ("x.pdf", b"%PDF-1.6\n%%EOF"),
    ):
        assert ContractForm(
            data, MultiValueDict({"document": [SimpleUploadedFile(name, payload)]})
        ).is_valid()
    invalid = ContractForm({**data, "end_date": "2025-01-01", "cost": -100})
    assert invalid.has_error("end_date") and invalid.has_error("cost")
