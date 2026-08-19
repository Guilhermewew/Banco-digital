from __future__ import annotations

from pydantic import BaseModel, Field


class ClienteCreate(BaseModel):
    nome: str = Field(..., min_length=2, max_length=120)
    cpf: str = Field(..., min_length=11, max_length=14)


class ClienteOut(BaseModel):
    nome: str
    cpf: str


class ContaCreate(BaseModel):
    cpf_cliente: str
    tipo: str = Field(..., pattern="^(corrente|poupanca)$")


class ContaOut(BaseModel):
    numero: int
    tipo: str
    saldo: float
    saldo_disponivel: float
    cliente: ClienteOut


class OperacaoValor(BaseModel):
    valor: float = Field(..., gt=0)


class TransferenciaCreate(BaseModel):
    numero_destino: int
    valor: float = Field(..., gt=0)
