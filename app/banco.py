"""
`Banco` é a fachada (facade) que a API consome: recebe comandos de alto
nível (adicionar cliente, criar conta, depositar, sacar, transferir),
aplica as regras de negócio usando as classes de `models.py` e
persiste o resultado em SQLite via `database.py`.
"""

from __future__ import annotations

from pathlib import Path

from app.database import DB_PATH, get_connection, init_db
from app.exceptions import (
    ClienteInexistenteError,
    ClienteJaExisteError,
    ContaInexistenteError,
    TipoContaInvalidoError,
)
from app.models import Cliente, Conta, ContaCorrente, ContaPoupanca

TIPOS_CONTA = {
    "corrente": ContaCorrente,
    "poupanca": ContaPoupanca,
}


class Banco:
    def __init__(self, nome: str, db_path: Path | str = DB_PATH):
        self.nome = nome
        self.db_path = db_path
        init_db(db_path)

    # ---------- Clientes ----------

    def adicionar_cliente(self, nome: str, cpf: str) -> Cliente:
        cliente = Cliente(nome=nome, cpf=cpf)
        with get_connection(self.db_path) as conn:
            existente = conn.execute(
                "SELECT 1 FROM clientes WHERE cpf = ?", (cliente.cpf,)
            ).fetchone()
            if existente:
                raise ClienteJaExisteError(cliente.cpf)
            conn.execute(
                "INSERT INTO clientes (cpf, nome) VALUES (?, ?)",
                (cliente.cpf, cliente.nome),
            )
        return cliente

    def buscar_cliente(self, cpf: str) -> Cliente:
        cpf_limpo = "".join(ch for ch in cpf if ch.isdigit())
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT * FROM clientes WHERE cpf = ?", (cpf_limpo,)
            ).fetchone()
        if not row:
            raise ClienteInexistenteError(cpf_limpo)
        return Cliente(nome=row["nome"], cpf=row["cpf"])

    def listar_clientes(self) -> list[Cliente]:
        with get_connection(self.db_path) as conn:
            rows = conn.execute("SELECT * FROM clientes ORDER BY nome").fetchall()
        return [Cliente(nome=r["nome"], cpf=r["cpf"]) for r in rows]

    # ---------- Contas ----------

    def criar_conta(self, cpf_cliente: str, tipo: str) -> Conta:
        if tipo not in TIPOS_CONTA:
            raise TipoContaInvalidoError(tipo)

        cliente = self.buscar_cliente(cpf_cliente)

        with get_connection(self.db_path) as conn:
            cursor = conn.execute(
                "INSERT INTO contas (cpf_cliente, tipo, saldo, limite, taxa_rendimento) "
                "VALUES (?, ?, 0, ?, ?)",
                (
                    cliente.cpf,
                    tipo,
                    500.0 if tipo == "corrente" else 0.0,
                    0.005 if tipo == "poupanca" else 0.0,
                ),
            )
            numero = cursor.lastrowid

        return self.buscar_conta(numero)

    def buscar_conta(self, numero: int) -> Conta:
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT * FROM contas WHERE numero = ?", (numero,)
            ).fetchone()
            if not row:
                raise ContaInexistenteError(numero)

            cliente_row = conn.execute(
                "SELECT * FROM clientes WHERE cpf = ?", (row["cpf_cliente"],)
            ).fetchone()
            cliente = Cliente(nome=cliente_row["nome"], cpf=cliente_row["cpf"])

            classe_conta = TIPOS_CONTA[row["tipo"]]
            if row["tipo"] == "corrente":
                conta = ContaCorrente(
                    numero=row["numero"], cliente=cliente, saldo=row["saldo"], limite=row["limite"]
                )
            else:
                conta = ContaPoupanca(
                    numero=row["numero"],
                    cliente=cliente,
                    saldo=row["saldo"],
                    taxa_rendimento=row["taxa_rendimento"],
                )

            transacoes = conn.execute(
                "SELECT * FROM transacoes WHERE numero_conta = ? ORDER BY id", (numero,)
            ).fetchall()
            from app.models import Transacao
            from datetime import datetime

            conta.historico = [
                Transacao(
                    tipo=t["tipo"],
                    valor=t["valor"],
                    saldo_apos=t["saldo_apos"],
                    descricao=t["descricao"] or "",
                    data=datetime.strptime(t["data"], "%Y-%m-%d %H:%M:%S.%f"),
                )
                for t in transacoes
            ]

        return conta

    def excluir_conta(self, numero: int) -> None:
        """Remove a conta e todo o seu histórico de transações.

        Encerrar a conta é permitido mesmo com saldo diferente de zero
        (não é objetivo deste projeto simular liquidação bancária real);
        a existência da conta é validada antes, então excluir um número
        inexistente levanta ContaInexistenteError normalmente.
        """
        self.buscar_conta(numero)  # garante que existe (levanta ContaInexistenteError)
        with get_connection(self.db_path) as conn:
            conn.execute("DELETE FROM transacoes WHERE numero_conta = ?", (numero,))
            conn.execute("DELETE FROM contas WHERE numero = ?", (numero,))

    def listar_contas(self, cpf_cliente: str | None = None) -> list[Conta]:
        with get_connection(self.db_path) as conn:
            if cpf_cliente:
                cpf_limpo = "".join(ch for ch in cpf_cliente if ch.isdigit())
                rows = conn.execute(
                    "SELECT numero FROM contas WHERE cpf_cliente = ? ORDER BY numero",
                    (cpf_limpo,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT numero FROM contas ORDER BY numero").fetchall()
        return [self.buscar_conta(r["numero"]) for r in rows]

    # ---------- Operações ----------

    def _salvar_conta(self, conta: Conta, novas_transacoes: list) -> None:
        with get_connection(self.db_path) as conn:
            conn.execute(
                "UPDATE contas SET saldo = ? WHERE numero = ?", (conta.saldo, conta.numero)
            )
            for t in novas_transacoes:
                conn.execute(
                    "INSERT INTO transacoes (numero_conta, tipo, valor, saldo_apos, descricao, data) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (conta.numero, t.tipo, t.valor, t.saldo_apos, t.descricao, str(t.data)),
                )

    def depositar(self, numero_conta: int, valor: float):
        conta = self.buscar_conta(numero_conta)
        transacao = conta.depositar(valor)
        self._salvar_conta(conta, [transacao])
        return conta

    def sacar(self, numero_conta: int, valor: float):
        conta = self.buscar_conta(numero_conta)
        transacao = conta.sacar(valor)  # polimorfismo: cada tipo de conta decide como sacar
        self._salvar_conta(conta, [transacao])
        return conta

    def transferir(self, numero_origem: int, numero_destino: int, valor: float):
        from app.exceptions import SaldoInsuficienteError, ValorInvalidoError

        if valor <= 0:
            raise ValorInvalidoError(valor)

        origem = self.buscar_conta(numero_origem)
        destino = self.buscar_conta(numero_destino)

        disponivel = origem.saldo_disponivel()
        if valor > disponivel:
            raise SaldoInsuficienteError(disponivel, valor)

        origem.saldo -= valor
        destino.saldo += valor

        t_origem = origem.registrar_transferencia(
            "transferencia_enviada", valor, f"Transferência para conta {destino.numero}"
        )
        t_destino = destino.registrar_transferencia(
            "transferencia_recebida", valor, f"Transferência de conta {origem.numero}"
        )

        self._salvar_conta(origem, [t_origem])
        self._salvar_conta(destino, [t_destino])
        return origem, destino

    def extrato(self, numero_conta: int) -> list[dict]:
        conta = self.buscar_conta(numero_conta)
        return conta.extrato()
