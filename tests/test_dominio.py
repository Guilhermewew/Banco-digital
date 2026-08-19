import pytest

from app.exceptions import (
    ClienteJaExisteError,
    ContaInexistenteError,
    SaldoInsuficienteError,
    ValorInvalidoError,
)


def test_adicionar_cliente(banco):
    cliente = banco.adicionar_cliente("Maria Silva", "111.222.333-44")
    assert cliente.nome == "Maria Silva"
    assert cliente.cpf == "11122233344"


def test_nao_permite_cpf_duplicado(banco):
    banco.adicionar_cliente("Maria Silva", "11122233344")
    with pytest.raises(ClienteJaExisteError):
        banco.adicionar_cliente("Outra Pessoa", "11122233344")


def test_criar_conta_corrente(banco):
    banco.adicionar_cliente("João Souza", "22233344455")
    conta = banco.criar_conta("22233344455", "corrente")
    assert conta.tipo == "corrente"
    assert conta.saldo == 0
    assert conta.limite == 500.0


def test_buscar_conta_inexistente(banco):
    with pytest.raises(ContaInexistenteError):
        banco.buscar_conta(9999)


def test_depositar_atualiza_saldo(banco):
    banco.adicionar_cliente("Ana Lima", "33344455566")
    conta = banco.criar_conta("33344455566", "poupanca")
    conta = banco.depositar(conta.numero, 100.0)
    assert conta.saldo == 100.0
    assert conta.extrato()[-1]["tipo"] == "deposito"


def test_deposito_valor_invalido(banco):
    banco.adicionar_cliente("Ana Lima", "33344455566")
    conta = banco.criar_conta("33344455566", "poupanca")
    with pytest.raises(ValorInvalidoError):
        banco.depositar(conta.numero, -10)


def test_conta_poupanca_nao_permite_saldo_negativo(banco):
    banco.adicionar_cliente("Carlos Melo", "44455566677")
    conta = banco.criar_conta("44455566677", "poupanca")
    banco.depositar(conta.numero, 50.0)
    with pytest.raises(SaldoInsuficienteError):
        banco.sacar(conta.numero, 100.0)


def test_conta_corrente_permite_cheque_especial(banco):
    """Prova o polimorfismo: mesma chamada `sacar`, política diferente por tipo."""
    banco.adicionar_cliente("Diego Rocha", "55566677788")
    conta = banco.criar_conta("55566677788", "corrente")
    banco.depositar(conta.numero, 50.0)
    # saldo=50, limite=500 -> consegue sacar 400 mesmo sem ter 400 em saldo
    conta = banco.sacar(conta.numero, 400.0)
    assert conta.saldo == -350.0


def test_conta_corrente_respeita_limite_do_cheque_especial(banco):
    banco.adicionar_cliente("Diego Rocha", "55566677788")
    conta = banco.criar_conta("55566677788", "corrente")
    with pytest.raises(SaldoInsuficienteError):
        banco.sacar(conta.numero, 501.0)  # saldo 0 + limite 500


def test_transferencia_entre_contas(banco):
    banco.adicionar_cliente("Bia Alves", "66677788899")
    banco.adicionar_cliente("Rafael Dias", "77788899900")
    origem = banco.criar_conta("66677788899", "corrente")
    destino = banco.criar_conta("77788899900", "poupanca")

    banco.depositar(origem.numero, 200.0)
    origem, destino = banco.transferir(origem.numero, destino.numero, 150.0)

    assert origem.saldo == 50.0
    assert destino.saldo == 150.0
    assert origem.extrato()[-1]["tipo"] == "transferencia_enviada"
    assert destino.extrato()[-1]["tipo"] == "transferencia_recebida"


def test_excluir_conta(banco):
    banco.adicionar_cliente("Sofia Rezende", "99900011122")
    conta = banco.criar_conta("99900011122", "corrente")
    banco.depositar(conta.numero, 100.0)

    banco.excluir_conta(conta.numero)

    with pytest.raises(ContaInexistenteError):
        banco.buscar_conta(conta.numero)


def test_excluir_conta_inexistente(banco):
    with pytest.raises(ContaInexistenteError):
        banco.excluir_conta(9999)


def test_rendimento_poupanca(banco):
    banco.adicionar_cliente("Elisa Prado", "88899900011")
    conta = banco.criar_conta("88899900011", "poupanca")
    banco.depositar(conta.numero, 1000.0)
    conta = banco.buscar_conta(conta.numero)
    conta.aplicar_rendimento()
    assert conta.saldo == pytest.approx(1005.0)
