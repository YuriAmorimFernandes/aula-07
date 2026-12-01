class ErroAplicacao(Exception):
    """Exceção base para erros controlados da aplicação."""

    def __init__(self, message: str, status_code: int = 400, details=None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.details = details

    def to_dict(self) -> dict:
        payload = {"error": self.message}
        if self.details is not None:
            payload["details"] = self.details
        return payload


class ErroValidacao(ErroAplicacao):
    """Exceção lançada quando os dados enviados na requisição são inválidos."""

    def __init__(self, message: str, details=None) -> None:
        super().__init__(message, status_code=400, details=details)


class ErroConflito(ErroAplicacao):
    """Exceção lançada quando há conflito de dados (ex.: usuário duplicado)."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=409)


class ErroAutenticacao(ErroAplicacao):
    """Exceção lançada quando as credenciais são inválidas."""

    def __init__(self, message: str = "Credenciais inválidas") -> None:
        super().__init__(message, status_code=401)


class RecursoNaoEncontrado(ErroAplicacao):
    """Exceção lançada quando um recurso solicitado não existe."""

    def __init__(self, message: str = "Recurso não encontrado") -> None:
        super().__init__(message, status_code=404)
