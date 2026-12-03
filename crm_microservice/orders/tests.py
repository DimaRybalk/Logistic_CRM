import pytest
from django.urls import reverse
from core.factories import CounterpartyFactory, LocationFactory, OrderFactory, OrderStopFactory
from rest_framework.test import APIClient
from orders.models import Order, OrderStop
from directory.tests.helpers import create_token

@pytest.mark.django_db
def test_show_others_orders():
    order1 = OrderFactory()
    order2 = OrderFactory(company_id = 2)
    token = create_token(1, "OWNER")
    api_client = APIClient()
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    url = reverse("order-list")
    response = api_client.get(url)
    assert response.status_code == 200
    data = response.json()
    ids = [item["id"] for item in data]
    assert order1.id in ids
    assert order2.id not in ids

@pytest.mark.django_db
def test_show_others_order_by_id():
    order1 = OrderFactory()
    order2 = OrderFactory(company_id = 2)
    token = create_token(1, "OWNER")
    api_client = APIClient()
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    url = reverse("order-detail", kwargs={"pk" : order2.id})
    response = api_client.get(url)
    assert response.status_code == 404

@pytest.mark.django_db
def test_permission_without_token():
    order1 = OrderFactory()
    api_client = APIClient()
    url = reverse("order-list")
    response = api_client.get(url)
    assert response.status_code == 401

@pytest.mark.django_db
def test_driver_permissions():
    order1 = OrderFactory()
    api_client = APIClient()
    token = create_token(1, "DRIVER")
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    url = reverse("order-list")
    response = api_client.get(url)
    assert response.status_code == 403

@pytest.mark.django_db
def test_viewer_permissions():
    order = OrderFactory()
    api_client = APIClient()
    token = create_token(1, "VIEWER")
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    url = reverse("order-list")
    response = api_client.get(url)
    assert response.status_code == 200
    client = CounterpartyFactory(company_id=1, is_client=True)
    new_data = {
        "client_id": client.id,
    }
    response_post = api_client.post(url, new_data, format="json")
    assert response_post.status_code == 403
    assert Order.objects.count() == 1
    
@pytest.mark.django_db
def test_order_creation_with_responsible_id_written():
    api_client = APIClient()
    token = create_token(1, "OWNER")
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    url = reverse("order-list") 
    client = CounterpartyFactory(company_id = 1, is_client = True)
    new_data = {
    "client_id": client.id,
    "company_id": 2,
    "responsible_id": 99,
    }
    response = api_client.post(url, new_data, format="json")
    assert response.status_code == 201
    data = response.json()
    order = Order.objects.get(id = data["id"])
    assert order.company_id == 1
    assert order.responsible_id == 1

@pytest.mark.django_db
def test_with_other_client_creation():
    api_client = APIClient()
    token = create_token(1, "OWNER")
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    url = reverse("order-list") 
    client = CounterpartyFactory(company_id = 2, is_client = True)
    new_data = {
    "client_id": client.id,
    "company_id": 1,
    "responsible_id": 1,
    }
    response = api_client.post(url, new_data, format="json")
    assert response.status_code == 400

@pytest.mark.django_db
def test_order_creation_with_stops():
    client = CounterpartyFactory(company_id = 1, is_client = True)
    api_client = APIClient()
    token = create_token(1, "OWNER")
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    url = reverse("order-list")
    location1 = LocationFactory(company_id = 1)
    location2 = LocationFactory(company_id = 1)
    new_data = {
        "client_id": client.id,
        "company_id": 1,
        "responsible_id": 1,
        "stops" : [
            {"location_id": location1.id,
            "sequence": 1,
            "stop_type": "LOADING",
            "planned_date": "2026-12-05",
            "notes": "Pickup goods from warehouse",},
            {"location_id": location2.id,
            "sequence": 2,
            "stop_type": "UNLOADING",
            "planned_date": "2026-12-06",
            "notes": "Pickup goods from warehouse",},
        ]
    }
    response = api_client.post(url, new_data, format="json")
    assert response.status_code == 201
    assert OrderStop.objects.count() == 2 

@pytest.mark.django_db
def test_patch_order_with_other_stop():
    api_client = APIClient()
    token = create_token(1, "OWNER")
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    location1 = LocationFactory(company_id = 1)
    new_order = OrderFactory(company_id = 1)
    order_stop1 = OrderStopFactory(order = new_order, company_id = 1, sequence = 1, stop_type = "LOADING")
    order_stop2 = OrderStopFactory(order = new_order, company_id = 1, sequence = 2, stop_type = "UNLOADING")
    url = reverse("order-detail", kwargs={"pk" : new_order.id})
    new_stop = {
        "stops" : [
            {
                "location_id": location1.id,
                "sequence": 1,
                "stop_type": "LOADING",
                "planned_date": "2026-12-05",
                "notes": "Pickup goods from warehouse",
            }
        ]
    }
    response = api_client.patch(url, new_stop, format="json")
    assert response.status_code == 200
    assert new_order.stops.count() == 1
    assert not OrderStop.objects.filter(id = order_stop1.id).exists()
    assert not OrderStop.objects.filter(id = order_stop2.id).exists()

@pytest.mark.django_db
def test_forwarder_change_permission():
    api_client = APIClient()
    token = create_token(1, "FORWARDER")
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    order = OrderFactory(company_id = 1, responsible_id = 1, status = "AT_LOADING")
    new_data = {
        "status" : "DRAFT"
    }
    url = reverse("order-detail", kwargs={"pk": order.id})
    response = api_client.patch(url, new_data, format="json")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "DRAFT"

@pytest.mark.django_db
def test_forwarder_change_denied():
    api_client = APIClient()
    token = create_token(1, "FORWARDER")
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    order = OrderFactory(company_id = 1, responsible_id = 2)
    new_data = {
        "status" : "DRAFT"
    }
    url = reverse("order-detail", kwargs={"pk": order.id})
    response = api_client.patch(url, new_data, format="json")
    assert response.status_code == 403

@pytest.mark.django_db
def test_forwarder_change_order_closed():
    api_client = APIClient()
    token = create_token(1, "FORWARDER")
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    order = OrderFactory(company_id = 1, responsible_id = 1, status = "CLOSED")
    new_data = {
        "status" : "DRAFT"
    }
    url = reverse("order-detail", kwargs={"pk": order.id})
    response = api_client.patch(url, new_data, format="json")
    assert response.status_code == 403

@pytest.mark.django_db
def test_forwarder_delete_order():
    api_client = APIClient()
    token = create_token(1, "FORWARDER")
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    order = OrderFactory(company_id = 1, responsible_id = 1)
    url = reverse("order-detail", kwargs={"pk": order.id})
    response = api_client.delete(url)
    assert response.status_code == 403
   
