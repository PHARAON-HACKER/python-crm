from secrets import token_urlsafe

import pytest
from django.contrib.auth.models import Group, Permission, User
from django.test import Client

from products.models import Product

from .conftest import employee

pytestmark = pytest.mark.django_db


def test_login_logout_and_anonymous_access(client: Client) -> None:
    for path in ("/", "/ads/statistic/", "/customers/new/", "/leads/1/convert/"):
        assert client.get(path)["Location"].startswith("/accounts/login/?next=")
    password = token_urlsafe()
    User.objects.create_user("test", password=password)
    assert (
        client.post("/accounts/login/", {"username": "test", "password": "bad"})
        .context["form"]
        .errors
    )
    response = client.post(
        "/accounts/login/", {"username": "test", "password": password}
    )
    assert response["Location"] == "/"
    assert client.get("/ads/statistic/").status_code == 403
    assert client.get("/accounts/logout/").status_code == 405
    assert client.get("/").status_code == 200
    assert client.post("/accounts/logout/")["Location"] == "/accounts/login/"
    assert client.get("/").status_code == 302


@pytest.mark.parametrize(
    ("role", "writable", "readable"),
    [
        ("Администратор", set(), set()),
        ("Оператор", {"leads"}, set()),
        ("Маркетолог", {"products", "ads"}, set()),
        ("Менеджер", {"contracts", "customers"}, {"leads"}),
    ],
)
def test_role_routes(
    client: Client, role: str, writable: set[str], readable: set[str]
) -> None:
    client.force_login(employee(role))
    assert client.get("/ads/statistic/").status_code == 200
    for section in ("products", "ads", "leads", "contracts", "customers"):
        root = f"/{section}/"
        can_view = section in writable | readable
        assert client.get(root).status_code == (200 if can_view else 403)
        assert client.get(root + "999/").status_code == (404 if can_view else 403)
        assert client.get(root + "999/delete/").status_code == 403
        assert client.post(root + "999/delete/").status_code == 403
        if section not in writable:
            for path in ("new/", "999/edit/"):
                assert client.get(root + path).status_code == 403
                assert client.post(root + path).status_code == 403
    if role != "Менеджер":
        assert client.get("/leads/999/convert/").status_code == 403
        assert client.post("/leads/999/convert/").status_code == 403


def test_staff_admin_can_manage_users_groups_and_assign_permissions(
    client: Client,
) -> None:
    admin = employee("Администратор")
    admin.is_staff = True
    admin.save()
    client.force_login(admin)
    for endpoint in ("user/", "group/", "user/add/", "group/add/"):
        assert client.get("/admin/auth/" + endpoint).status_code == 200
    target = User.objects.create_user("new")
    response = client.post(
        f"/admin/auth/user/{target.pk}/change/",
        {
            "username": target.username,
            "groups": [Group.objects.get(name="Оператор").pk],
            "is_active": "on",
            "user_permissions": [Permission.objects.get(codename="delete_lead").pk],
            "date_joined_0": "2026-01-01",
            "date_joined_1": "12:00:00",
            "_save": "1",
        },
    )
    assert response.status_code == 302
    assert target.has_perms(["leads.view_lead", "leads.delete_lead"])


def test_delete_requires_permission_confirmation_and_csrf(product: Product) -> None:
    client = Client(enforce_csrf_checks=True)
    user = employee("Маркетолог")
    user.user_permissions.add(Permission.objects.get(codename="delete_product"))
    client.force_login(user)
    path = f"/products/{product.pk}/delete/"
    assert client.get(path).status_code == 200
    assert client.post(path).status_code == 403
    token = client.cookies["csrftoken"].value
    assert client.delete(path, HTTP_X_CSRFTOKEN=token).status_code == 405
    assert Product.objects.filter(pk=product.pk).exists()
    assert client.post(path, HTTP_X_CSRFTOKEN=token).status_code == 302
    assert not Product.objects.exists()


def test_staff_flag_alone_never_grants_write_access(
    client: Client, product: Product
) -> None:
    staff = User.objects.create_user("staff", is_staff=True)
    client.force_login(staff)
    assert client.get("/admin/").status_code == 200
    own_page = f"/admin/auth/user/{staff.pk}/change/"
    assert client.post(own_page, {"is_superuser": "on"}).status_code == 403
    staff.refresh_from_db()
    assert not staff.is_superuser
    root = "/admin/products/product/"
    assert client.get(root).status_code == 403
    staff.groups.add(Group.objects.get(name="Маркетолог"))
    assert client.get(root).status_code == 200
    assert client.get(root + "add/").status_code == 403
    assert client.post(f"{root}{product.pk}/change/", {"cost": 1}).status_code == 403
    assert (
        client.post(f"{root}{product.pk}/delete/", {"post": "yes"}).status_code == 403
    )
