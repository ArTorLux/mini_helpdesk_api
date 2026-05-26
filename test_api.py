# test_api.py
from fastapi.testclient import TestClient
from database import set_test_db, reset_db, create_ticket, get_ticket_by_id
from api import app
import pytest

# Ustawiamy testową bazę danych RAZ przed wszystkimi testami
set_test_db()

# TestClient symuluje klienta HTTP – działa w pamięci, bez uruchamiania serwera
client = TestClient(app)


# Fixture – uruchamiane przed KAŻDYM testem
@pytest.fixture(autouse=True)
def clean_db():
    """Czyści i inicjuje testową bazę danych przed każdym testem."""
    reset_db()
    yield  # tu wykonuje się test
    # Można dodać sprzątanie po teście, ale reset przed testem wystarcza


# ---------- TESTY ----------


def test_root():
    """Sprawdza, czy główny endpoint żyje."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"Mini Helpdesk API": "Gotowe"}


def test_create_ticket():
    """Tworzy zgłoszenie i sprawdza, czy zwrócono poprawne dane."""
    payload = {
        "title": "Awaria drukarki",
        "description": "Nie pobiera papieru",
        "reporter": "Jan Kowalski",
    }
    response = client.post("/tickets", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "nowe"
    assert "id" in data
    assert isinstance(data["id"], int)


def test_create_ticket_validation():
    """Próbuje utworzyć zgłoszenie z pustym tytułem – powinien być błąd walidacji."""
    payload = {"title": "", "reporter": "Jan"}  # puste
    response = client.post("/tickets", json=payload)
    assert response.status_code == 422  # Unprocessable Entity – błąd walidacji Pydantic


def test_get_all_tickets_empty():
    """Pobiera listę, gdy baza jest pusta."""
    response = client.get("/tickets")
    assert response.status_code == 200
    assert response.json() == []


def test_get_all_tickets_with_data():
    """Dodaje dwa zgłoszenia i sprawdza, czy oba są zwracane."""
    client.post("/tickets", json={"title": "Problem 1", "reporter": "A"})
    client.post("/tickets", json={"title": "Problem 2", "reporter": "B"})
    response = client.get("/tickets")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert data[0]["title"] == "Problem 2"  # ORDER BY id DESC – najnowsze pierwsze


def test_get_tickets_filter_by_status():
    """Testuje filtrowanie GET /tickets?status=nowe."""
    client.post("/tickets", json={"title": "T1", "reporter": "A"})
    client.post("/tickets", json={"title": "T2", "reporter": "B"})
    # Dodajemy ręcznie zgłoszenie o innym statusie
    create_ticket("T3", "", "C")
    # Zmieniamy status pierwszego na "w trakcie"
    ticket_id = get_ticket_by_id(1)[0]
    from database import update_ticket_status

    update_ticket_status(ticket_id, "w trakcie")

    response = client.get("/tickets?status=nowe")
    data = response.json()
    assert len(data) == 2
    for ticket in data:
        assert ticket["status"] == "nowe"


def test_get_single_ticket():
    """Pobiera pojedyncze zgłoszenie po ID."""
    client.post("/tickets", json={"title": "Test", "reporter": "X"})
    response = client.get("/tickets/1")
    assert response.status_code == 200
    assert response.json()["title"] == "Test"


def test_get_nonexistent_ticket():
    """Próbuje pobrać zgłoszenie, które nie istnieje."""
    response = client.get("/tickets/999")
    assert response.status_code == 404
    assert "Nie znaleziono" in response.json()["detail"]


def test_change_status_valid():
    """Poprawna zmiana statusu: nowe -> w trakcie."""
    client.post("/tickets", json={"title": "T", "reporter": "R"})
    response = client.patch("/tickets/1/status", json={"status": "w trakcie"})
    assert response.status_code == 200
    assert "w trakcie" in response.json()["message"]
    # Sprawdź, czy w bazie faktycznie zmieniono
    ticket = client.get("/tickets/1").json()
    assert ticket["status"] == "w trakcie"


def test_change_status_invalid_transition():
    """Próba niedozwolonej zmiany: nowe -> zamkniete (pomija 'w trakcie')."""
    client.post("/tickets", json={"title": "T", "reporter": "R"})
    response = client.patch("/tickets/1/status", json={"status": "zamkniete"})
    assert response.status_code == 400
    assert "Nie można zmienić" in response.json()["detail"]


def test_change_status_nonexistent_ticket():
    """Próba zmiany statusu dla nieistniejącego zgłoszenia."""
    response = client.patch("/tickets/999/status", json={"status": "w trakcie"})
    assert response.status_code == 404


def test_delete_ticket():
    """Usuwa zgłoszenie i sprawdza, że już nie istnieje."""
    client.post("/tickets", json={"title": "Do usunięcia", "reporter": "R"})
    response = client.delete("/tickets/1")
    assert response.status_code == 200
    # Sprawdź, że nie można go już pobrać
    response = client.get("/tickets/1")
    assert response.status_code == 404


def test_delete_nonexistent_ticket():
    """Próba usunięcia nieistniejącego zgłoszenia."""
    response = client.delete("/tickets/999")
    assert response.status_code == 404
