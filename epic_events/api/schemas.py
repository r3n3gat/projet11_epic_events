from __future__ import annotations
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field
from epic_events.domain.models import Department

# Auth
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# Users
class UserCreate(BaseModel):
    email: EmailStr
    name: str
    department: Department
    password: str


class UserUpdate(BaseModel):
    name: Optional[str] = None
    department: Optional[Department] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None


class UserOut(BaseModel):
    id: int
    email: EmailStr
    name: str
    department: Department
    is_active: bool

    class Config:
        from_attributes = True


# Clients
class ClientCreate(BaseModel):
    company_name: str = Field(min_length=1)
    email: EmailStr
    phone: Optional[str] = None
    sales_contact_email: Optional[EmailStr] = None


class ClientUpdate(BaseModel):
    company_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    sales_contact_email: Optional[EmailStr] = None


class ClientOut(BaseModel):
    id: int
    company_name: str
    # IMPORTANT: laisser en str pour ne pas casser quand la base contient des emails "de test"
    email: str
    phone: Optional[str] = None
    sales_contact_id: Optional[int] = None

    class Config:
        from_attributes = True


# Contracts
class ContractCreate(BaseModel):
    client_id: int
    total_amount: float
    amount_due: float
    sales_contact_email: Optional[EmailStr] = None


class ContractUpdate(BaseModel):
    # on garde client_id ici : la couche service sait maintenant le gérer proprement
    client_id: Optional[int] = None
    total_amount: Optional[float] = None
    amount_due: Optional[float] = None
    is_signed: Optional[bool] = None
    sales_contact_email: Optional[EmailStr] = None


class ContractOut(BaseModel):
    id: int
    client_id: int
    sales_contact_id: Optional[int] = None
    total_amount: float
    amount_due: float
    is_signed: bool

    class Config:
        from_attributes = True


# Events
class EventCreate(BaseModel):
    contract_id: int
    start: datetime
    end: datetime
    location: Optional[str] = None
    notes: Optional[str] = None
    support_email: Optional[EmailStr] = None


class EventUpdate(BaseModel):
    contract_id: Optional[int] = None
    start: Optional[datetime] = None
    end: Optional[datetime] = None
    location: Optional[str] = None
    notes: Optional[str] = None
    support_email: Optional[EmailStr] = None


class EventOut(BaseModel):
    id: int
    contract_id: int
    support_contact_id: Optional[int] = None
    start_date: datetime
    end_date: datetime
    location: Optional[str] = None
    notes: Optional[str] = None

    class Config:
        from_attributes = True
