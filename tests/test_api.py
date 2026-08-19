def test_criar_cliente(client):
    resp = client.post("/api/clientes", json={"nome": "Maria Silva", "cpf": "11122233344"})
    assert resp.status_code == 201
    assert resp.json()["nome"] == "Maria Silva"


def test_criar_cliente_duplicado_retorna_409(client):
    client.post("/api/clientes", json={"nome": "Maria Silva", "cpf": "11122233344"})
    resp = client.post("/api/clientes", json={"nome": "Maria Silva", "cpf": "11122233344"})
    assert resp.status_code == 409


def test_criar_conta_para_cliente_inexistente(client):
    resp = client.post("/api/contas", json={"cpf_cliente": "00000000000", "tipo": "corrente"})
    assert resp.status_code == 404


def test_fluxo_completo_deposito_saque(client):
    client.post("/api/clientes", json={"nome": "João Souza", "cpf": "22233344455"})
    conta_resp = client.post(
        "/api/contas", json={"cpf_cliente": "22233344455", "tipo": "corrente"}
    )
    numero = conta_resp.json()["numero"]

    dep = client.post(f"/api/contas/{numero}/depositar", json={"valor": 300.0})
    assert dep.json()["saldo"] == 300.0

    saque = client.post(f"/api/contas/{numero}/sacar", json={"valor": 100.0})
    assert saque.json()["saldo"] == 200.0


def test_saque_maior_que_limite_retorna_422(client):
    client.post("/api/clientes", json={"nome": "Ana Lima", "cpf": "33344455566"})
    conta_resp = client.post(
        "/api/contas", json={"cpf_cliente": "33344455566", "tipo": "poupanca"}
    )
    numero = conta_resp.json()["numero"]

    resp = client.post(f"/api/contas/{numero}/sacar", json={"valor": 50.0})
    assert resp.status_code == 422


def test_extrato_retorna_lista_de_transacoes(client):
    client.post("/api/clientes", json={"nome": "Carlos Melo", "cpf": "44455566677"})
    conta_resp = client.post(
        "/api/contas", json={"cpf_cliente": "44455566677", "tipo": "corrente"}
    )
    numero = conta_resp.json()["numero"]
    client.post(f"/api/contas/{numero}/depositar", json={"valor": 50.0})

    resp = client.get(f"/api/contas/{numero}/extrato")
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.json()[0]["tipo"] == "deposito"


def test_transferencia_via_api(client):
    client.post("/api/clientes", json={"nome": "Bia Alves", "cpf": "55566677788"})
    client.post("/api/clientes", json={"nome": "Rafael Dias", "cpf": "66677788899"})
    origem = client.post(
        "/api/contas", json={"cpf_cliente": "55566677788", "tipo": "corrente"}
    ).json()
    destino = client.post(
        "/api/contas", json={"cpf_cliente": "66677788899", "tipo": "poupanca"}
    ).json()

    client.post(f"/api/contas/{origem['numero']}/depositar", json={"valor": 500.0})
    resp = client.post(
        f"/api/contas/{origem['numero']}/transferir",
        json={"numero_destino": destino["numero"], "valor": 200.0},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["origem"]["saldo"] == 300.0
    assert body["destino"]["saldo"] == 200.0


def test_conta_inexistente_retorna_404(client):
    resp = client.get("/api/contas/99999")
    assert resp.status_code == 404


def test_excluir_conta_via_api(client):
    client.post("/api/clientes", json={"nome": "Sofia Rezende", "cpf": "99900011122"})
    conta = client.post(
        "/api/contas", json={"cpf_cliente": "99900011122", "tipo": "corrente"}
    ).json()

    resp = client.delete(f"/api/contas/{conta['numero']}")
    assert resp.status_code == 204

    resp = client.get(f"/api/contas/{conta['numero']}")
    assert resp.status_code == 404


def test_excluir_conta_inexistente_retorna_404(client):
    resp = client.delete("/api/contas/99999")
    assert resp.status_code == 404
