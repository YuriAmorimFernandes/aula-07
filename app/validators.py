from flask import request
from exceptions import ErroValidacao


def obter_json_obrigatorio() -> dict:
    """Extrai e valida que o corpo da requisição é um objeto JSON válido."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ErroValidacao(
            "Corpo da requisição deve ser um JSON válido",
            details={"body": "Envie um objeto JSON com Content-Type: application/json"},
        )
    return data


def validar_usuario_payload(data: dict) -> tuple[str, str]:
    """Valida os campos de entrada para cadastro e login de usuário."""
    erros = {}
    username = data.get("username")
    password = data.get("password")

    if not isinstance(username, str) or not username.strip():
        erros["username"] = "Campo obrigatório e deve ser uma string não vazia."
    elif len(username.strip()) > 80:
        erros["username"] = "Deve ter no máximo 80 caracteres."

    if not isinstance(password, str) or not password.strip():
        erros["password"] = "Campo obrigatório e deve ser uma string não vazia."

    if erros:
        raise ErroValidacao("Dados de usuário inválidos", details=erros)

    return username.strip(), password


def validar_tarefa_criacao(data: dict) -> tuple[str, str]:
    """Valida os campos de entrada para criação de tarefa."""
    erros = {}
    titulo = data.get("titulo")
    descricao = data.get("descricao", "")

    if not isinstance(titulo, str) or not titulo.strip():
        erros["titulo"] = "Título é obrigatório e deve ser uma string não vazia."
    elif len(titulo.strip()) > 120:
        erros["titulo"] = "Título deve ter no máximo 120 caracteres."

    if descricao is None:
        descricao = ""
    elif not isinstance(descricao, str):
        erros["descricao"] = "Descrição deve ser uma string."
    elif len(descricao) > 255:
        erros["descricao"] = "Descrição deve ter no máximo 255 caracteres."

    if erros:
        raise ErroValidacao("Dados da tarefa inválidos", details=erros)

    return titulo.strip(), descricao


def validar_tarefa_atualizacao(data: dict) -> dict:
    """Valida os campos opcionais enviados para atualização de tarefa."""
    erros = {}
    atualizacoes = {}

    if "titulo" in data:
        titulo = data["titulo"]
        if not isinstance(titulo, str) or not titulo.strip():
            erros["titulo"] = "Título deve ser uma string não vazia."
        elif len(titulo.strip()) > 120:
            erros["titulo"] = "Título deve ter no máximo 120 caracteres."
        else:
            atualizacoes["titulo"] = titulo.strip()

    if "descricao" in data:
        descricao = data["descricao"]
        if descricao is None:
            atualizacoes["descricao"] = ""
        elif not isinstance(descricao, str):
            erros["descricao"] = "Descrição deve ser uma string."
        elif len(descricao) > 255:
            erros["descricao"] = "Descrição deve ter no máximo 255 caracteres."
        else:
            atualizacoes["descricao"] = descricao

    if "concluida" in data:
        concluida = data["concluida"]
        if not isinstance(concluida, bool):
            erros["concluida"] = "Campo concluida deve ser um booleano (true ou false)."
        else:
            atualizacoes["concluida"] = concluida

    if erros:
        raise ErroValidacao("Dados inválidos para atualização da tarefa", details=erros)

    if not atualizacoes:
        raise ErroValidacao(
            "Nenhum campo válido informado para atualização",
            details={"campos_aceitos": ["titulo", "descricao", "concluida"]},
        )

    return atualizacoes
