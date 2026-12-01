from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.exc import SQLAlchemyError
from database import db
from exceptions import ErroAplicacao, RecursoNaoEncontrado
from models.tarefa import Tarefa
from validators import (
    obter_json_obrigatorio,
    validar_tarefa_atualizacao,
    validar_tarefa_criacao,
)

tarefas_bp = Blueprint('tarefas', __name__)


# Criar uma nova tarefa
@tarefas_bp.route('/create', methods=['POST'])
@jwt_required()
def create_tarefa():
    usuario_id = int(get_jwt_identity())
    data = obter_json_obrigatorio()
    titulo, descricao = validar_tarefa_criacao(data)

    tarefa = Tarefa(titulo=titulo, descricao=descricao, usuario_id=usuario_id)

    try:
        db.session.add(tarefa)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise ErroAplicacao('Erro ao criar tarefa no banco de dados', status_code=500)
    else:
        return jsonify({'message': 'Tarefa criada com sucesso', 'id': tarefa.id}), 201


# Listar tarefas do usuário logado
@tarefas_bp.route('/', methods=['GET'])
@jwt_required()
def list_tarefas():
    usuario_id = int(get_jwt_identity())
    tasks = Tarefa.query.filter_by(usuario_id=usuario_id).all()
    result = [
        {
            'id': t.id,
            'titulo': t.titulo,
            'descricao': t.descricao,
            'concluida': t.concluida,
            'data': t.data.isoformat(),
        }
        for t in tasks
    ]
    return jsonify(result), 200


# Atualizar tarefa
@tarefas_bp.route('/<int:tarefa_id>', methods=['PUT'])
@jwt_required()
def update_tarefa(tarefa_id):
    usuario_id = int(get_jwt_identity())
    tarefa = Tarefa.query.filter_by(id=tarefa_id, usuario_id=usuario_id).first()

    if not tarefa:
        raise RecursoNaoEncontrado('Tarefa não encontrada')

    data = obter_json_obrigatorio()
    atualizacoes = validar_tarefa_atualizacao(data)

    for campo, valor in atualizacoes.items():
        setattr(tarefa, campo, valor)

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise ErroAplicacao('Erro ao atualizar tarefa no banco de dados', status_code=500)
    else:
        return jsonify({'message': 'Tarefa atualizada com sucesso'}), 200


# Deletar tarefa
@tarefas_bp.route('/<int:tarefa_id>', methods=['DELETE'])
@jwt_required()
def delete_tarefa(tarefa_id):
    usuario_id = int(get_jwt_identity())
    tarefa = Tarefa.query.filter_by(id=tarefa_id, usuario_id=usuario_id).first()

    if not tarefa:
        raise RecursoNaoEncontrado('Tarefa não encontrada')

    try:
        db.session.delete(tarefa)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise ErroAplicacao('Erro ao excluir tarefa no banco de dados', status_code=500)
    else:
        return jsonify({'message': 'Tarefa excluída com sucesso'}), 200
