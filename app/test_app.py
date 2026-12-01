import os
import unittest
from unittest.mock import patch

from app import create_app
from database import db
from models.tarefa import Tarefa
from models.usuario import Usuario


class TestAppFlask(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            {
                "TESTING": True,
                "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
                "JWT_SECRET_KEY": "chave-de-teste-secreta-com-32-bytes!",
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def _cadastrar_e_logar(self, username="yuri", password="senha123") -> dict:
        self.client.post(
            "/api/usuarios/cadastro",
            json={"username": username, "password": password},
        )
        resp_login = self.client.post(
            "/api/usuarios/login",
            json={"username": username, "password": password},
        )
        token = resp_login.get_json()["token"]
        return {"Authorization": f"Bearer {token}"}

    # --- Testes de configuração e modelos ---

    def test_jwt_secret_key_por_variavel_de_ambiente(self):
        with patch.dict(os.environ, {"JWT_SECRET_KEY": "segredo-producao-env"}):
            app_env = create_app({"SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
            self.assertEqual(app_env.config["JWT_SECRET_KEY"], "segredo-producao-env")

    def test_modelo_usuario_hash_e_verificacao_senha(self):
        with self.app.app_context():
            usuario = Usuario(username="maria")
            usuario.set_password("minha_senha_segura")
            db.session.add(usuario)
            db.session.commit()

            self.assertNotEqual(usuario.password_hash, "minha_senha_segura")
            self.assertTrue(usuario.check_password("minha_senha_segura"))
            self.assertFalse(usuario.check_password("senha_errada"))

    def test_modelo_tarefa_valores_padrao_e_relacionamento(self):
        with self.app.app_context():
            usuario = Usuario(username="carlos")
            usuario.set_password("123456")
            db.session.add(usuario)
            db.session.commit()

            tarefa = Tarefa(
                titulo="Estudar Flask",
                descricao="Revisar blueprints e JWT",
                usuario_id=usuario.id,
            )
            db.session.add(tarefa)
            db.session.commit()

            self.assertFalse(tarefa.concluida)
            self.assertIsNotNone(tarefa.data)
            self.assertEqual(tarefa.owner.username, "carlos")

    # --- Testes de endpoints de usuários ---

    def test_cadastro_usuario_sucesso_e_duplicado(self):
        resp = self.client.post(
            "/api/usuarios/cadastro",
            json={"username": "ana", "password": "secret"},
        )
        self.assertEqual(resp.status_code, 201)
        self.assertIn("id", resp.get_json())

        resp_dup = self.client.post(
            "/api/usuarios/cadastro",
            json={"username": "ana", "password": "secret"},
        )
        self.assertEqual(resp_dup.status_code, 409)
        self.assertEqual(resp_dup.get_json()["error"], "Usuário já existe")

    def test_cadastro_usuario_validacao_erros(self):
        resp_sem_json = self.client.post("/api/usuarios/cadastro", data="invalido")
        self.assertEqual(resp_sem_json.status_code, 400)
        self.assertIn("error", resp_sem_json.get_json())

        resp_vazio = self.client.post(
            "/api/usuarios/cadastro",
            json={"username": "   ", "password": ""},
        )
        self.assertEqual(resp_vazio.status_code, 400)
        body = resp_vazio.get_json()
        self.assertIn("details", body)
        self.assertIn("username", body["details"])
        self.assertIn("password", body["details"])

    def test_login_sucesso_e_credenciais_invalidas(self):
        self.client.post(
            "/api/usuarios/cadastro",
            json={"username": "joao", "password": "correta"},
        )

        resp_ok = self.client.post(
            "/api/usuarios/login",
            json={"username": "joao", "password": "correta"},
        )
        self.assertEqual(resp_ok.status_code, 200)
        self.assertIn("token", resp_ok.get_json())

        resp_erro = self.client.post(
            "/api/usuarios/login",
            json={"username": "joao", "password": "errada"},
        )
        self.assertEqual(resp_erro.status_code, 401)
        self.assertEqual(resp_erro.get_json()["error"], "Credenciais inválidas")

    # --- Testes de endpoints de tarefas ---

    def test_tarefas_sem_token_retorna_401(self):
        resp = self.client.get("/api/tarefas/")
        self.assertEqual(resp.status_code, 401)
        self.assertIn("error", resp.get_json())

    def test_crud_completo_tarefas_e_isolamento_entre_usuarios(self):
        headers_u1 = self._cadastrar_e_logar("usuario1", "senha1")
        headers_u2 = self._cadastrar_e_logar("usuario2", "senha2")

        # Criar tarefa
        resp_create = self.client.post(
            "/api/tarefas/create",
            json={"titulo": "Primeira tarefa", "descricao": "Detalhes"},
            headers=headers_u1,
        )
        self.assertEqual(resp_create.status_code, 201)
        tarefa_id = resp_create.get_json()["id"]

        # Listar tarefas do usuario1 e garantir que usuario2 não vê
        resp_list_u1 = self.client.get("/api/tarefas/", headers=headers_u1)
        self.assertEqual(resp_list_u1.status_code, 200)
        self.assertEqual(len(resp_list_u1.get_json()), 1)

        resp_list_u2 = self.client.get("/api/tarefas/", headers=headers_u2)
        self.assertEqual(resp_list_u2.status_code, 200)
        self.assertEqual(len(resp_list_u2.get_json()), 0)

        # Outro usuário não pode atualizar ou deletar tarefa do usuario1
        resp_put_u2 = self.client.put(
            f"/api/tarefas/{tarefa_id}",
            json={"concluida": True},
            headers=headers_u2,
        )
        self.assertEqual(resp_put_u2.status_code, 404)

        # Atualizar tarefa como dono
        resp_put = self.client.put(
            f"/api/tarefas/{tarefa_id}",
            json={"titulo": "Tarefa atualizada", "concluida": True},
            headers=headers_u1,
        )
        self.assertEqual(resp_put.status_code, 200)

        tarefas = self.client.get("/api/tarefas/", headers=headers_u1).get_json()
        self.assertEqual(tarefas[0]["titulo"], "Tarefa atualizada")
        self.assertTrue(tarefas[0]["concluida"])

        # Deletar tarefa
        resp_del = self.client.delete(
            f"/api/tarefas/{tarefa_id}",
            headers=headers_u1,
        )
        self.assertEqual(resp_del.status_code, 200)

        resp_del_again = self.client.delete(
            f"/api/tarefas/{tarefa_id}",
            headers=headers_u1,
        )
        self.assertEqual(resp_del_again.status_code, 404)

    def test_validacao_erros_tarefas(self):
        headers = self._cadastrar_e_logar("validador", "senha123")

        resp_sem_titulo = self.client.post(
            "/api/tarefas/create",
            json={"descricao": "Sem título"},
            headers=headers,
        )
        self.assertEqual(resp_sem_titulo.status_code, 400)
        self.assertIn("titulo", resp_sem_titulo.get_json()["details"])

        resp_ok = self.client.post(
            "/api/tarefas/create",
            json={"titulo": "Tarefa válida"},
            headers=headers,
        )
        tarefa_id = resp_ok.get_json()["id"]

        resp_bool_invalido = self.client.put(
            f"/api/tarefas/{tarefa_id}",
            json={"concluida": "sim"},
            headers=headers,
        )
        self.assertEqual(resp_bool_invalido.status_code, 400)
        self.assertIn("concluida", resp_bool_invalido.get_json()["details"])

        resp_sem_campos = self.client.put(
            f"/api/tarefas/{tarefa_id}",
            json={},
            headers=headers,
        )
        self.assertEqual(resp_sem_campos.status_code, 400)


if __name__ == "__main__":
    unittest.main()
