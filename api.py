from fastapi import FastAPI, HTTPException
from database import init_db, create_ticket, get_all_tickets, get_ticket_by_id, update_ticket_status, delete_ticket_by_id
from models import TicketCreate, TicketStatusUpdate
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(lifespan=lifespan)

# Lista dozwolonych przejść statusów
ALLOWED_TRANSITIONS = {
    "nowe": ["w trakcie"],
    "w trakcie": ["zamkniete"],
    "zamkniete": []  # nie można zmienić
}

@app.get("/")    
async def root():
    return {"Mini Helpdesk API": "Gotowe"}    

@app.post("/tickets")
def create_new_ticket(ticket: TicketCreate):
    ticket_id = create_ticket(ticket.title, ticket.description, ticket.reporter)
    return {"id": ticket_id, "status": "nowe"}

@app.get("/tickets")
def read_tickets(status: str = None):
    rows = get_all_tickets(status)
    result = []
    for row in rows:
        result.append({
            "id": row[0],
            "title": row[1],
            "description": row[2],
            "status": row[3],
            "reporter": row[4],
            "created_at": row[5],
            "updated_at": row[6]
        })
    return result

@app.get("/tickets/{ticket_id}")
def read_ticket(ticket_id: int):
    row = get_ticket_by_id(ticket_id)
    if not row:
        raise HTTPException(status_code=404, detail="Nie znaleziono zgłoszenia")
    return {
        "id": row[0],
        "title": row[1],
        "description": row[2],
        "status": row[3],
        "reporter": row[4],
        "created_at": row[5],
        "updated_at": row[6]
    }

@app.patch("/tickets/{ticket_id}/status")
def change_ticket_status(ticket_id: int, status_update: TicketStatusUpdate):
    new_status = status_update.status
    # 1. Sprawdź, czy status jest w ogóle poprawny
    if new_status not in ALLOWED_TRANSITIONS:
        raise HTTPException(status_code=400, detail="Niedozwolony status")
    
    # 2. Pobierz obecny ticket
    ticket = get_ticket_by_id(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Nie znaleziono zgłoszenia")
    
    current_status = ticket[3]  # indeks 3 = status w krotce
    
    # 3. Walidacja przejścia
    if new_status not in ALLOWED_TRANSITIONS.get(current_status, []):
        raise HTTPException(status_code=400, detail=f"Nie można zmienić statusu z '{current_status}' na '{new_status}'")
    
    update_ticket_status(ticket_id, new_status)
    return {"message": f"Status zmieniony na {new_status}"}

@app.delete("/tickets/{ticket_id}")
def remove_ticket(ticket_id: int):
    if not get_ticket_by_id(ticket_id):
        raise HTTPException(status_code=404, detail="Nie znaleziono zgłoszenia")
    delete_ticket_by_id(ticket_id)
    return {"message": "Usunięto zgłoszenie"}