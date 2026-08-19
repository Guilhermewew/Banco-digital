"""
Modelos de domínio do Banco Digital.

Este módulo concentra a regra de negócio pura (sem SQL, sem HTTP).
`Conta` define o contrato comum e `ContaCorrente` / `ContaPoupanca`
sobrescrevem `sacar()` para expressar políticas diferentes de saque
via polimorfismo, em vez de `if tipo == "corrente"` espalhado pelo
código.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from app.exceptions import SaldoInsuficienteError, ValorInvalidoError


@dataclass
class Cliente:
    nome: str
    cpf: str

    def __post_init__(self) -> None:
        self.cpf = "".join(ch for ch in self.cpf if ch.isdigit())


@dataclass
class Transacao:
    tipo: str  # 'deposito' | 'saque' | 'transferencia_enviada' | 'transferencia_recebida'
    valor: float
    saldo_apos: float
    descricao: str = ""
    data: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict:
        return {
            "tipo": self.tipo,
            "valor": round(self.valor, 2),
            "saldo_apos": round(self.saldo_apos, 2),
            "descricao": self.descricao,
            "data": self.data.strftime("%d/%m/%Y %H:%M:%S"),
        }


class Conta:
    """Classe base para qualquer tipo de conta bancária."""

    tipo = "base"

    def __init__(self, numero: int, cliente: Cliente, saldo: float = 0.0):
        self.numero = numero
        self.cliente = cliente
        self.saldo = saldo
        self.historico: list[Transacao] = []

    def depositar(self, valor: float) -> Transacao:
        if valor <= 0:
            raise ValorInvalidoError(valor)
        self.saldo += valor
        transacao = Transacao("deposito", valor, self.saldo, "Depósito em conta")
        self.historico.append(transacao)
        return transacao

    def sacar(self, valor: float) -> Transacao:
        """Comportamento padrão: só permite sacar até o saldo disponível.

        Subclasses sobrescrevem este método para expressar políticas
        próprias (ex.: cheque especial na conta corrente).
        """
        if valor <= 0:
            raise ValorInvalidoError(valor)
        if valor > self.saldo:
            raise SaldoInsuficienteError(self.saldo, valor)
        self.saldo -= valor
        transacao = Transacao("saque", valor, self.saldo, "Saque em conta")
        self.historico.append(transacao)
        return transacao

    def saldo_disponivel(self) -> float:
        """Quanto a conta consegue efetivamente sacar agora (usado na UI)."""
        return self.saldo

    def registrar_transferencia(self, tipo: str, valor: float, descricao: str) -> Transacao:
        transacao = Transacao(tipo, valor, self.saldo, descricao)
        self.historico.append(transacao)
        return transacao

    def extrato(self) -> list[dict]:
        return [t.to_dict() for t in self.historico]


class ContaCorrente(Conta):
    """Conta corrente com limite de cheque especial (overdraft)."""

    tipo = "corrente"

    def __init__(self, numero: int, cliente: Cliente, saldo: float = 0.0, limite: float = 500.0):
        super().__init__(numero, cliente, saldo)
        self.limite = limite

    def sacar(self, valor: float) -> Transacao:
        if valor <= 0:
            raise ValorInvalidoError(valor)
        disponivel = self.saldo + self.limite
        if valor > disponivel:
            raise SaldoInsuficienteError(disponivel, valor)
        self.saldo -= valor
        transacao = Transacao("saque", valor, self.saldo, "Saque em conta corrente")
        self.historico.append(transacao)
        return transacao

    def saldo_disponivel(self) -> float:
        return self.saldo + self.limite


class ContaPoupanca(Conta):
    """Conta poupança: sem cheque especial, mas rende juros periódicos."""

    tipo = "poupanca"

    def __init__(self, numero: int, cliente: Cliente, saldo: float = 0.0, taxa_rendimento: float = 0.005):
        super().__init__(numero, cliente, saldo)
        self.taxa_rendimento = taxa_rendimento

    def aplicar_rendimento(self) -> Transacao:
        rendimento = round(self.saldo * self.taxa_rendimento, 2)
        self.saldo += rendimento
        transacao = Transacao(
            "rendimento", rendimento, self.saldo, "Rendimento da poupança"
        )
        self.historico.append(transacao)
        return transacao
