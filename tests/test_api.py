import pytest

from app import app


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def payload(**kwargs):
    base = {
        "amount": 150000,
        "months": 18,
        "rate": 9.5,
        "payment_type": "annuity",
        "prepayments": [],
        "prepayment_strategy": "reduce_payment",
        "installment": False,
    }
    base.update(kwargs)
    return base


def test_calc_endpoint_ok(client):
    resp = client.post("/api/calc", json=payload())
    assert resp.status_code == 200
    data = resp.get_json()
    assert "schedule" in data
    assert len(data["schedule"]) > 0
    assert "summary" in data


def test_export_endpoint_ok(client):
    resp = client.post("/api/export", json=payload(rate=0, installment=True))
    assert resp.status_code == 200
    assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in resp.mimetype

