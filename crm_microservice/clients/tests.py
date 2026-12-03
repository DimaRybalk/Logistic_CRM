from django.urls import reverse
import pytest
from core.factories import CounterpartyFactory, LocationFactory
from directory.tests.helpers import create_token
from rest_framework.test import APIClient
from .models import Counterparty

@pytest.mark.django_db
def test_show_other_counterparty():
    counterparty1 = CounterpartyFactory(company_id = 1, is_client = True)
    counterparty2 = CounterpartyFactory(company_id = 2, is_client = False)
    token = create_token(1, "OWNER")
    api_client = APIClient()
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    url = reverse("counterparty-list")
    response = api_client.get(url)
    assert response.status_code == 200
    data = response.json()
    ids = [item["id"] for item in data]
    assert counterparty1.id in ids
    assert counterparty2.id not in ids

@pytest.mark.django_db
def test_show_others_counterparty_by_id():
    counterparty1 = CounterpartyFactory(is_client = True)
    counterparty2 = CounterpartyFactory(company_id = 2, is_client = True)
    token = create_token(1, "OWNER")
    api_client = APIClient()
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    url = reverse("counterparty-detail", kwargs={"pk" : counterparty2.id})
    response = api_client.get(url)
    assert response.status_code == 404

@pytest.mark.django_db
def test_permission_counterparty_without_token():
    order1 = CounterpartyFactory(is_client = True)
    api_client = APIClient()
    url = reverse("counterparty-list")
    response = api_client.get(url)
    assert response.status_code == 401

@pytest.mark.django_db
def test_counterparty_driver_permissions():
    counterparty1 = CounterpartyFactory(is_client = 1)
    api_client = APIClient()
    token = create_token(1, "DRIVER")
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    url = reverse("counterparty-list")
    response = api_client.get(url)
    assert response.status_code == 403

@pytest.mark.django_db
def test_counterparty_viewer_permissions():
    counterparty = CounterpartyFactory(is_client = True, name = "123")
    api_client = APIClient()
    token = create_token(1, "VIEWER")
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    url = reverse("counterparty-list")
    response = api_client.get(url)
    assert response.status_code == 403
    new_data = {
        "is_carrier" : True,
        "name": "321",
    }
    response_post = api_client.post(url, new_data, format="json")
    assert response_post.status_code == 403
    assert Counterparty.objects.count() == 1

@pytest.mark.django_db
def test_delete_others_counterparty():
    token = create_token(1, "OWNER")
    counterparty_other = CounterpartyFactory(company_id = 2)
    api_client = APIClient()
    api_client.credentials(HTTP_AUTHORIZATION = f"Bearer {token}")
    url = reverse("counterparty-detail", kwargs={"pk": counterparty_other.id})
    response = api_client.delete(url)
    assert response.status_code == 404
    counterparty_other.refresh_from_db()
    assert counterparty_other.company_id == 2

@pytest.mark.django_db
def test_create_counterparty():
    token = create_token(1, "OWNER")
    api_client = APIClient()
    api_client.credentials(HTTP_AUTHORIZATION = f"Bearer {token}")
    url = reverse("counterparty-list")
    new_data = {
            "is_carrier" : True,
            "name": "321",
        }
    response_post = api_client.post(url, new_data, format="json")
    assert response_post.status_code == 201
    assert Counterparty.objects.count() == 1

@pytest.mark.django_db
def test_create_counterparty_without_role():
    token = create_token(1, "OWNER")
    api_client = APIClient()
    api_client.credentials(HTTP_AUTHORIZATION = f"Bearer {token}")
    url = reverse("counterparty-list")
    new_data = {
            "is_carrier" : False,
            "is_client" : False,
            "name": "321",
        }
    response_post = api_client.post(url, new_data, format="json")
    assert response_post.status_code == 400
    assert Counterparty.objects.count() == 0

@pytest.mark.django_db
def test_create_counterparty_with_others_location():
    token = create_token(1, "OWNER")
    api_client = APIClient()
    api_client.credentials(HTTP_AUTHORIZATION = f"Bearer {token}")
    url = reverse("counterparty-list")
    location = LocationFactory(company_id = 2)
    new_data = {
            "is_carrier" : True,
            "location_id": location.id,
            "name": "321",
        }
    response_post = api_client.post(url, new_data, format="json")
    assert response_post.status_code == 400
    assert "location_id" in response_post.json()