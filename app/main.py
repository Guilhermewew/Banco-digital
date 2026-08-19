"""
Banco Digital — Módulo Principal da API

Expõe uma API REST (FastAPI) sobre a camada de domínio em `banco.py`,
e serve a interface web (SPA em HTML/CSS/JS puro) que consome essa
API via fetch/AJAX.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.banco import Banco
from app.exceptions import (
    BancoDigitalError,
    ClienteInexistenteError,
    ClienteJaExisteError,
    ContaInexistenteError,
    SaldoInsuficienteError,
    TipoContaInvalidoError,
    ValorInvalidoError,
)
from app.schemas import (
    ClienteCreate,
    ClienteOut,
    ContaCreate,
    ContaOut,
    OperacaoValor,
    TransferenciaCreate,
)

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="Banco Digital API",
    description="API de um sistema bancário digital com contas corrente e poupança.",
    version="1.0.0",
)

banco = Banco("Banco Digital")

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


# ---------- Tradução de exceções de domínio -> HTTP ----------

ERROR_STATUS = {
    ClienteJaExisteError: 409,
    ClienteInexistenteError: 404,
    ContaInexistenteError: 404,
    SaldoInsuficienteError: 422,
    TipoContaInvalidoError: 422,
    ValorInvalidoError: 422,
}


def _raise_http(erro: BancoDigitalError):
    status = ERROR_STATUS.get(type(erro), 400)
    raise HTTPException(status_code=status, detail=str(erro))


def _conta_out(conta) -> ContaOut:
    return ContaOut(
        numero=conta.numero,
        tipo=conta.tipo,
        saldo=round(conta.saldo, 2),
        saldo_disponivel=round(conta.saldo_disponivel(), 2),
        cliente=ClienteOut(nome=conta.cliente.nome, cpf=conta.cliente.cpf),
    )


# ---------- Frontend ----------


@app.get("/")
def home():
    return FileResponse(BASE_DIR / "templates" / "index.html")


# ---------- Clientes ----------


@app.post("/api/clientes", response_model=ClienteOut, status_code=201)
def criar_cliente(payload: ClienteCreate):
    try:
        cliente = banco.adicionar_cliente(payload.nome, payload.cpf)
    except BancoDigitalError as erro:
        _raise_http(erro)
    return ClienteOut(nome=cliente.nome, cpf=cliente.cpf)


@app.get("/api/clientes", response_model=list[ClienteOut])
def listar_clientes():
    return [ClienteOut(nome=c.nome, cpf=c.cpf) for c in banco.listar_clientes()]


# ---------- Contas ----------


@app.post("/api/contas", response_model=ContaOut, status_code=201)
def criar_conta(payload: ContaCreate):
    try:
        conta = banco.criar_conta(payload.cpf_cliente, payload.tipo)
    except BancoDigitalError as erro:
        _raise_http(erro)
    return _conta_out(conta)


@app.get("/api/contas", response_model=list[ContaOut])
def listar_contas(cpf_cliente: str | None = None):
    return [_conta_out(c) for c in banco.listar_contas(cpf_cliente)]


@app.get("/api/contas/{numero}", response_model=ContaOut)
def obter_conta(numero: int):
    try:
        conta = banco.buscar_conta(numero)
    except BancoDigitalError as erro:
        _raise_http(erro)
    return _conta_out(conta)


@app.delete("/api/contas/{numero}", status_code=204)
def excluir_conta(numero: int):
    try:
        banco.excluir_conta(numero)
    except BancoDigitalError as erro:
        _raise_http(erro)


@app.get("/api/contas/{numero}/extrato")
def extrato_conta(numero: int):
    try:
        return banco.extrato(numero)
    except BancoDigitalError as erro:
        _raise_http(erro)


@app.post("/api/contas/{numero}/depositar", response_model=ContaOut)
def depositar(numero: int, payload: OperacaoValor):
    try:
        conta = banco.depositar(numero, payload.valor)
    except BancoDigitalError as erro:
        _raise_http(erro)
    return _conta_out(conta)


@app.post("/api/contas/{numero}/sacar", response_model=ContaOut)
def sacar(numero: int, payload: OperacaoValor):
    try:
        conta = banco.sacar(numero, payload.valor)
    except BancoDigitalError as erro:
        _raise_http(erro)
    return _conta_out(conta)


@app.post("/api/contas/{numero}/transferir")
def transferir(numero: int, payload: TransferenciaCreate):
    try:
        origem, destino = banco.transferir(numero, payload.numero_destino, payload.valor)
    except BancoDigitalError as erro:
        _raise_http(erro)
    return {"origem": _conta_out(origem), "destino": _conta_out(destino)}
