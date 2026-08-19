"""
Exceções de domínio do Banco Digital.

Mantidas separadas do resto da aplicação para que a camada de API
possa capturá-las e traduzi-las em respostas HTTP com códigos e
mensagens apropriados, sem acoplar regra de negócio a detalhe de
transporte (HTTP).
"""


class BancoDigitalError(Exception):
    """Classe raiz para qualquer erro de domínio do Banco Digital."""


class ClienteJaExisteError(BancoDigitalError):
    """Levantada ao tentar cadastrar um CPF que já possui cliente."""

    def __init__(self, cpf: str):
        super().__init__(f"Já existe um cliente cadastrado com o CPF {cpf}.")
        self.cpf = cpf


class ClienteInexistenteError(BancoDigitalError):
    """Levantada ao referenciar um CPF sem cliente cadastrado."""

    def __init__(self, cpf: str):
        super().__init__(f"Nenhum cliente encontrado com o CPF {cpf}.")
        self.cpf = cpf


class ContaInexistenteError(BancoDigitalError):
    """Levantada ao referenciar um número de conta inexistente."""

    def __init__(self, numero: int):
        super().__init__(f"Nenhuma conta encontrada com o número {numero}.")
        self.numero = numero


class SaldoInsuficienteError(BancoDigitalError):
    """Levantada quando um saque/transferência excede o limite disponível."""

    def __init__(self, saldo_disponivel: float, valor_solicitado: float):
        super().__init__(
            f"Saldo insuficiente. Disponível: R${saldo_disponivel:.2f}, "
            f"solicitado: R${valor_solicitado:.2f}."
        )
        self.saldo_disponivel = saldo_disponivel
        self.valor_solicitado = valor_solicitado


class ValorInvalidoError(BancoDigitalError):
    """Levantada quando um valor de operação é zero ou negativo."""

    def __init__(self, valor: float):
        super().__init__(f"O valor da operação deve ser positivo. Recebido: {valor}.")
        self.valor = valor


class TipoContaInvalidoError(BancoDigitalError):
    """Levantada quando o tipo de conta solicitado não existe."""

    def __init__(self, tipo: str):
        super().__init__(
            f"Tipo de conta '{tipo}' inválido. Use 'corrente' ou 'poupanca'."
        )
        self.tipo = tipo
