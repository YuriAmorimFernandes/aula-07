import os
from flask import Flask, jsonify
from flask_bcrypt import Bcrypt
from flask_jwt_extended import JWTManager
from werkzeug.exceptions import HTTPException
from database import db
from exceptions import ErroAplicacao

bcrypt = Bcrypt()
jwt = JWTManager()


def create_app(test_config: dict | None = None):
    app = Flask(__name__)

    # Configurações do app
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get(
        'DATABASE_URI', 'sqlite:///database.db'
    )
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['JWT_SECRET_KEY'] = os.environ.get(
        'JWT_SECRET_KEY', 'chave-super-secreta'
    )

    if test_config:
        app.config.update(test_config)

    # Inicialização das extensões
    db.init_app(app)
    bcrypt.init_app(app)
    jwt.init_app(app)

    # Handlers de erro para autenticação JWT
    @jwt.unauthorized_loader
    def handle_missing_token(reason):
        return jsonify({'error': 'Token de autenticação ausente', 'details': reason}), 401

    @jwt.invalid_token_loader
    def handle_invalid_token(reason):
        return jsonify({'error': 'Token de autenticação inválido', 'details': reason}), 401

    @jwt.expired_token_loader
    def handle_expired_token(jwt_header, jwt_payload):
        return jsonify({'error': 'Token de autenticação expirado'}), 401

    # Handlers globais de exceções
    @app.errorhandler(ErroAplicacao)
    def handle_erro_aplicacao(error):
        return jsonify(error.to_dict()), error.status_code

    @app.errorhandler(HTTPException)
    def handle_http_exception(error):
        return jsonify({'error': error.name, 'details': error.description}), error.code

    @app.errorhandler(Exception)
    def handle_unexpected_exception(error):
        db.session.rollback()
        return jsonify({'error': 'Erro interno do servidor'}), 500

    # Importação dos models (importante para o SQLAlchemy reconhecer as tabelas)
    from models.usuario import Usuario
    from models.tarefa import Tarefa

    # Registro das rotas
    from routes.usuarios import usuarios_bp
    from routes.tarefas import tarefas_bp

    app.register_blueprint(usuarios_bp, url_prefix='/api/usuarios')
    app.register_blueprint(tarefas_bp, url_prefix='/api/tarefas')

    with app.app_context():
        db.create_all()

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
