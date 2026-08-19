# 🏦 Cofre — Banco Digital

Sistema bancário digital full-stack construído em Python: API REST (FastAPI)
sobre uma camada de domínio orientada a objetos, persistência em SQLite e
uma interface web escura e animada consumindo tudo via fetch/AJAX.

> Projeto pessoal para consolidar conceitos de POO (herança, polimorfismo,
> exceções customizadas) aplicados a um backend real, com API testada e
> uma camada de apresentação própria por cima.

## ✨ Funcionalidades

- Cadastro de clientes (CPF único)
- Abertura de **conta corrente** (com cheque especial) ou **conta poupança**
  (com rendimento) — mesma interface `Conta`, comportamento de saque
  diferente por **polimorfismo**
- Depósito, saque e transferência entre contas
- Extrato completo por conta
- Exceções de domínio próprias (`SaldoInsuficienteError`,
  `ContaInexistenteError`, `ClienteJaExisteError`, etc.), traduzidas para
  códigos HTTP coerentes na API
- Interface web em tema "cofre": dial animado tipo hodômetro mostrando o
  saldo, extrato com atualização em tempo real, sem dependência de
  framework de frontend

## 🧱 Arquitetura

```
app/
├── models.py       # Domínio puro: Cliente, Conta, ContaCorrente, ContaPoupanca
├── exceptions.py   # Exceções de negócio
├── banco.py        # Fachada que liga domínio + persistência
├── database.py     # Camada SQLite (schema e conexão)
├── schemas.py       # Contratos Pydantic da API
├── main.py         # Rotas FastAPI + tradução de exceções em HTTP
├── static/          # CSS e JS da interface
└── templates/        # HTML da SPA
tests/
├── test_dominio.py  # Regras de negócio isoladas (sem HTTP)
└── test_api.py       # Testes de integração via TestClient
```

A regra de negócio (`app/models.py`) não conhece SQLite nem HTTP — pode ser
testada isoladamente, reaproveitada em outro contexto (CLI, outro
framework) e é onde o polimorfismo entre `ContaCorrente` e `ContaPoupanca`
acontece:

```python
class Conta:
    def sacar(self, valor):
        if valor > self.saldo:
            raise SaldoInsuficienteError(...)
        ...

class ContaCorrente(Conta):
    def sacar(self, valor):          # usa cheque especial
        disponivel = self.saldo + self.limite
        ...

class ContaPoupanca(Conta):
    def aplicar_rendimento(self):    # exclusivo da poupança
        ...
```

## 🚀 Como rodar

```bash
git clone https://github.com/Guilhermewew/banco-digital.git
cd banco-digital

python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

Acesse `http://127.0.0.1:8000`. A documentação interativa da API fica em
`http://127.0.0.1:8000/docs` (gerada automaticamente pelo FastAPI).

### Com Docker

```bash
docker build -t banco-digital .
docker run -p 8000:8000 banco-digital
```

## ✅ Testes

19 testes cobrindo domínio (regras de negócio, polimorfismo, exceções) e
API (integração via `TestClient`):

```bash
pip install -r requirements-dev.txt
pytest -v
```

## 🛠️ Stack

Python · FastAPI · Pydantic · SQLite · HTML/CSS/JS vanilla · pytest

## 📌 Próximos passos

- [ ] Autenticação (login por CPF + senha)
- [ ] Extrato filtrável por período
- [ ] Deploy público (Render)
