from flask import Blueprint, jsonify
from flask_jwt_extended import create_access_token
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from database import db
from exceptions import ErroAplicacao, ErroAutenticacao, ErroConflito
from models.usuario import Usuario
from validators import obter_json_obrigatorio, validar_usuario_payload

usuarios_bp = Blueprint('usuarios', __name__)


# Registro de usuário
@usuarios_bp.route('/cadastro', methods=['POST'])
def cadastro():
    data = obter_json_obrigatorio()
    username, password = validar_usuario_payload(data)

    if Usuario.query.filter_by(username=username).first():
        raise ErroConflito('Usuário já existe')

    usuario = Usuario(username=username)
    usuario.set_password(password)

    try:
        db.session.add(usuario)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ErroConflito('Usuário já existe')
    except SQLAlchemyError:
        db.session.rollback()
        raise ErroAplicacao('Erro ao salvar usuário no banco de dados', status_code=500)
    else:
        return jsonify({'message': 'Usuário criado com sucesso', 'id': usuario.id}), 201


# Login e geração de token JWT
@usuarios_bp.route('/login', methods=['POST'])
def login():
    data = obter_json_obrigatorio()
    username, password = validar_usuario_payload(data)

    usuario = Usuario.query.filter_by(username=username).first()
    if not usuario or not usuario.check_password(password):
        raise ErroAutenticacao('Credenciais inválidas')

    token = create_access_token(identity=str(usuario.id))
    return jsonify({'token': token}), 200
