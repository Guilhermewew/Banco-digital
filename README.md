<div align="center">

# 🏦 Cofre — Banco Digital

**Sistema bancário digital full-stack em Python** — API REST, domínio orientado a objetos com polimorfismo, persistência em SQLite e uma interface própria construída do zero.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.141-009688?style=flat-square&logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-07405E?style=flat-square&logo=sqlite&logoColor=white)
![Tests](https://img.shields.io/badge/testes-23%20passing-e0304a?style=flat-square&logo=pytest&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?style=flat-square&logo=docker&logoColor=white)
![License](https://img.shields.io/badge/licença-MIT-lightgrey?style=flat-square)

[Demonstração](#-demonstração) •
[Instalação](#-como-rodar) •
[Arquitetura](#-arquitetura) •
[API](#-endpoints-da-api) •
[Testes](#-testes)

</div>

---

## 📖 Sobre o projeto

O **Cofre** é um sistema bancário digital construído para consolidar, na prática,
conceitos de programação orientada a objetos (herança, polimorfismo, exceções
customizadas) aplicados a um backend real — com API testada, persistência em
banco de dados e uma camada de apresentação própria por cima, sem depender de
nenhum framework de frontend.

A regra de negócio não conhece SQLite nem HTTP: `ContaCorrente` e
`ContaPoupanca` herdam de `Conta` e implementam `sacar()` de formas
diferentes — uma com cheque especial, outra sem overdraft — usando
**polimorfismo real**, não `if tipo == "corrente"` espalhado pelo código.

<details>
<summary><strong>🎯 Por que esse projeto existe</strong></summary>
<br>

Comecei estudando POO num curso de Python e, em vez de parar no exercício,
decidi construir minha própria versão com arquitetura de produção: API REST
documentada automaticamente, testes automatizados, containerização com
Docker e uma interface visual desenhada do zero.

</details>

---

## 🎥 Demonstração

<!--
  Adicione aqui um GIF ou screenshot da interface rodando.
  Sugestão: grave a tela abrindo uma conta, fazendo um depósito
  e mostrando o dial animado, salve em docs/demo.gif e troque o link abaixo.
-->
<div align="center">
  <img src="docs/demo.gif" alt="Demonstração do Cofre — Banco Digital" width="720">
  <p><em>Substitua por um GIF/print real da sua interface antes de publicar.</em></p>
</div>

O tema visual foi desenhado como um **cofre digital**: carmesim como cor de
marca, dourado nos detalhes do "instrumento físico" (o dial que mostra o
saldo, as tags de tipo de conta), sobre um fundo quase-preto com leve tom de
vinho. O saldo é exibido em um mostrador tipo hodômetro, que anima a cada
movimentação.

---

## 🧱 Arquitetura

```mermaid
flowchart LR
    UI["Interface Web<br/>HTML · CSS · JS"] -- "fetch / JSON" --> API["FastAPI<br/>rotas + validação Pydantic"]
    API --> Facade["Banco<br/>(fachada)"]
    Facade --> Domain["Modelos de domínio<br/>Conta → ContaCorrente / ContaPoupanca"]
    Facade --> DB[("SQLite")]
    Domain -. "sacar() por polimorfismo" .-> Domain
```

```
app/
├── models.py       # Domínio puro: Cliente, Conta, ContaCorrente, ContaPoupanca
├── exceptions.py   # Exceções de negócio (SaldoInsuficienteError, etc.)
├── banco.py        # Fachada que liga domínio + persistência
├── database.py     # Camada SQLite (schema e conexão)
├── schemas.py      # Contratos Pydantic da API
├── main.py         # Rotas FastAPI + tradução de exceções em HTTP
├── static/         # CSS e JS da interface
└── templates/      # HTML da SPA
tests/
├── test_dominio.py # Regras de negócio isoladas (sem HTTP)
└── test_api.py     # Testes de integração via TestClient
```

<details>
<summary><strong>💡 Por que separar domínio de API?</strong></summary>
<br>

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

`app/models.py` não importa nada de FastAPI ou SQLite — pode ser testado
isoladamente e reaproveitado em outro contexto (CLI, outro framework web).
A camada `banco.py` é quem liga esse domínio à persistência, e `main.py`
traduz as exceções de domínio em códigos HTTP coerentes (404, 409, 422).

</details>

---

## 🚀 Como rodar

<details open>
<summary><strong>Local com venv</strong></summary>
<br>

```bash
git clone https://github.com/Guilhermewew/banco-digital.git
cd banco-digital

python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

Acesse **http://127.0.0.1:8000** para a interface, e
**http://127.0.0.1:8000/docs** para a documentação interativa da API
(gerada automaticamente pelo FastAPI/Swagger).

</details>

<details>
<summary><strong>Com Docker</strong></summary>
<br>

```bash
docker build -t banco-digital .
docker run -p 8000:8000 banco-digital
```

</details>

---

## 🔌 Endpoints da API

| Método   | Rota                              | Descrição                                  |
|----------|------------------------------------|---------------------------------------------|
| `POST`   | `/api/clientes`                    | Cadastra um cliente (CPF único)             |
| `GET`    | `/api/clientes`                    | Lista todos os clientes                     |
| `POST`   | `/api/contas`                      | Abre uma conta (`corrente` ou `poupanca`)   |
| `GET`    | `/api/contas`                      | Lista contas (filtro opcional por CPF)      |
| `GET`    | `/api/contas/{numero}`             | Detalhe de uma conta                        |
| `DELETE` | `/api/contas/{numero}`             | Exclui a conta e seu histórico              |
| `POST`   | `/api/contas/{numero}/depositar`   | Depósito                                    |
| `POST`   | `/api/contas/{numero}/sacar`       | Saque (respeita cheque especial na corrente)|
| `POST`   | `/api/contas/{numero}/transferir`  | Transferência entre contas                  |
| `GET`    | `/api/contas/{numero}/extrato`     | Extrato completo da conta                   |

<details>
<summary><strong>Exemplo de requisição</strong></summary>
<br>

```bash
curl -X POST http://127.0.0.1:8000/api/contas/1/sacar \
  -H "Content-Type: application/json" \
  -d '{"valor": 150.00}'
```

Erros de negócio voltam com status e mensagem coerentes:

```json
{
  "detail": "Saldo insuficiente. Disponível: R$500.00, solicitado: R$800.00."
}
```

</details>

---

## ✅ Testes

23 testes cobrindo domínio (regras de negócio, polimorfismo, exceções) e
API (integração via `TestClient`):

```bash
pip install -r requirements-dev.txt
pytest -v
```

---

## 🛠️ Stack

`Python` · `FastAPI` · `Pydantic` · `SQLite` · `HTML/CSS/JS vanilla` · `pytest` · `Docker`

---

## 📌 Roadmap

- [ ] Autenticação (login por CPF + senha)
- [ ] Extrato filtrável por período
- [ ] Deploy público (Render)
- [ ] CI com GitHub Actions rodando a suíte de testes a cada push

---

<div align="center">

Feito por [Guilherme](https://github.com/Guilhermewew) · sinta-se à vontade para abrir uma issue ou sugerir melhorias.

</div>
