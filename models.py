from pydantic import BaseModel, Field
from typing import Optional
class TicketCreate(BaseModel):
    """Model do tworzenia zgłoszenia – nie podajemy id, statusu, dat"""
    title: str = Field(..., min_length=1, max_length=100)
    description: str = ""
    reporter: str = Field(..., min_length=1)

class TicketStatusUpdate(BaseModel):
    """Model do zmiany statusu"""
    status: str  # później zwalidujemy dozwolone wartości

class TicketResponse(BaseModel):
    """Model do zwracania danych z bazy"""
    id: int
    title: str
    description: str
    status: str
    reporter: str
    created_at: str
    updated_at: str