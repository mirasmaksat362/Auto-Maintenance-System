import pytest
import database

from datetime import date, timedelta


@pytest.fixture
def client(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_PATH",
        tmp_path / "test_service.db"
    )

    from app import app

    app.config["TESTING"] = True

    database.init_db()

    with app.test_client() as client:
        yield client


def add_vehicle(client):

    return client.post("/vehicles", data={
        "brand": "Toyota",
        "model": "Camry",
        "year": 2022,
        "plate_number": "TEST001",
        "mileage": 45000,
        "owner": "Test User"
    }, follow_redirects=True)


def add_maintenance(client, planned_date):

    return client.post("/maintenance", data={
        "vehicle_id": 1,
        "service_type": "Май ауыстыру",
        "planned_date": planned_date,
        "planned_mileage": 50000,
        "cost": 25000,
        "description": "Тест"
    }, follow_redirects=True)


# 1. Басты бетті тексеру

def test_dashboard(client):

    response = client.get("/")

    assert response.status_code == 200


# 2. Автокөлік тіркеуді тексеру

def test_add_vehicle(client):

    response = add_vehicle(client)

    assert response.status_code == 200

    conn = database.get_db_connection()

    try:
        count = conn.execute(
            "SELECT COUNT(*) FROM vehicles"
        ).fetchone()[0]

        assert count == 1

    finally:
        conn.close()


# 3. Қайталанатын нөмірді тексеру

def test_duplicate_vehicle(client):

    add_vehicle(client)

    response = add_vehicle(client)

    assert response.status_code == 400


# 4. ТҚК жоспарлауды тексеру

def test_add_maintenance(client):

    add_vehicle(client)

    future = (
        date.today() + timedelta(days=5)
    ).isoformat()

    response = add_maintenance(client, future)

    assert response.status_code == 200

    conn = database.get_db_connection()

    try:
        item = conn.execute(
            "SELECT * FROM maintenance"
        ).fetchone()

        assert item["status"] == "Жоспарланған"

    finally:
        conn.close()


# 5. Өткен мерзімді анықтау

def test_overdue_maintenance(client):

    add_vehicle(client)

    past = (
        date.today() - timedelta(days=5)
    ).isoformat()

    add_maintenance(client, past)

    client.get("/")

    conn = database.get_db_connection()

    try:
        status = conn.execute(
            "SELECT status FROM maintenance"
        ).fetchone()[0]

        assert status == "Мерзімі өткен"

    finally:
        conn.close()


# 6. Қызметті аяқтау

def test_complete_maintenance(client):

    add_vehicle(client)

    future = (
        date.today() + timedelta(days=5)
    ).isoformat()

    add_maintenance(client, future)

    response = client.post(
        "/maintenance/complete/1",
        follow_redirects=True
    )

    assert response.status_code == 200

    conn = database.get_db_connection()

    try:
        status = conn.execute(
            "SELECT status FROM maintenance"
        ).fetchone()[0]

        assert status == "Орындалған"

    finally:
        conn.close()


# 7. Жөндеу тарихын тексеру

def test_repair_history(client):

    add_vehicle(client)

    response = client.post("/history", data={
        "vehicle_id": 1,
        "repair_type": "Май ауыстыру",
        "repair_date": date.today().isoformat(),
        "mileage": 46000,
        "cost": 25000,
        "description": "Тест"
    }, follow_redirects=True)

    assert response.status_code == 200

    conn = database.get_db_connection()

    try:
        cost = conn.execute(
            "SELECT cost FROM repair_history"
        ).fetchone()[0]

        assert cost == 25000

    finally:
        conn.close()


# 8. Хабарламаларды тексеру

def test_notifications(client):

    add_vehicle(client)

    future = (
        date.today() + timedelta(days=5)
    ).isoformat()

    add_maintenance(client, future)

    response = client.get("/notifications")

    assert response.status_code == 200

    conn = database.get_db_connection()

    try:
        count = conn.execute(
            "SELECT COUNT(*) FROM notifications"
        ).fetchone()[0]

        assert count > 0

    finally:
        conn.close()


# 9. Есептер бетін тексеру

def test_reports(client):

    response = client.get("/reports")

    assert response.status_code == 200


# 10. ЖИ көмекшісі бетін тексеру

def test_ai_page(client):

    response = client.get("/ai")

    assert response.status_code == 200
