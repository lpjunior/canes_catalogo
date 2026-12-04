import builtins
import os
import runpy
from pathlib import Path
from unittest.mock import patch
from wsgiref.util import setup_testing_defaults

from asgiref.testing import ApplicationCommunicator
from django.test import AsyncRequestFactory, SimpleTestCase, override_settings

RAIZ = Path(__file__).resolve().parents[2]


@override_settings(ALLOWED_HOSTS=["testserver"])
class InicializacaoTests(SimpleTestCase):
    def test_wsgi_entrega_pagina_inicial(self):
        from config.wsgi import application

        ambiente = {}
        setup_testing_defaults(ambiente)
        ambiente["HTTP_HOST"] = "testserver"
        respostas = []

        def iniciar_resposta(status, headers):
            respostas.append((status, dict(headers)))

        response = application(ambiente, iniciar_resposta)
        try:
            conteudo = b"".join(response)
        finally:
            response.close()
        self.assertEqual(respostas[0][0], "200 OK")
        self.assertIn("text/html", respostas[0][1]["Content-Type"])
        self.assertIn(b"CANES", conteudo)

    async def test_asgi_entrega_pagina_inicial(self):
        from config.asgi import application

        scope = AsyncRequestFactory().get("/").scope
        comunicador = ApplicationCommunicator(application, scope)
        await comunicador.send_input({"type": "http.request", "body": b"", "more_body": False})
        inicio = await comunicador.receive_output(timeout=5)
        self.assertEqual(inicio["type"], "http.response.start")
        self.assertEqual(inicio["status"], 200)
        conteudo = b""
        while True:
            mensagem = await comunicador.receive_output(timeout=5)
            self.assertEqual(mensagem["type"], "http.response.body")
            conteudo += mensagem.get("body", b"")
            if not mensagem.get("more_body", False):
                break
        await comunicador.wait(timeout=5)
        self.assertIn(b"CANES", conteudo)

    def test_settings_utiliza_chave_definida_no_ambiente(self):
        with patch.dict(os.environ, {"DJANGO_SECRET_KEY": "chave-apenas-para-teste"}):
            with patch("secrets.token_urlsafe") as gerar:
                configuracao = runpy.run_path(str(RAIZ / "config/settings.py"))
        self.assertEqual(configuracao["SECRET_KEY"], "chave-apenas-para-teste")
        gerar.assert_not_called()

    def test_settings_gera_chave_temporaria_quando_nao_configurada(self):
        with patch.dict(os.environ):
            os.environ.pop("DJANGO_SECRET_KEY", None)
            with patch("secrets.token_urlsafe", return_value="chave-temporaria") as gerar:
                configuracao = runpy.run_path(str(RAIZ / "config/settings.py"))
        gerar.assert_called_once_with(50)
        self.assertEqual(configuracao["SECRET_KEY"], "chave-temporaria")

    def test_manage_encaminha_argumentos_para_o_django(self):
        import manage

        with patch.object(manage.sys, "argv", ["manage.py", "check"]):
            with patch("django.core.management.execute_from_command_line") as executar:
                manage.main()
        executar.assert_called_once_with(["manage.py", "check"])

    def test_manage_exibe_erro_util_quando_django_nao_esta_disponivel(self):
        import manage

        importar = builtins.__import__

        def importar_sem_django(nome, *args, **kwargs):
            if nome == "django.core.management":
                raise ImportError("Django indisponível no ambiente de teste")
            return importar(nome, *args, **kwargs)

        with patch("builtins.__import__", side_effect=importar_sem_django):
            with self.assertRaisesRegex(ImportError, "Couldn't import Django") as erro:
                manage.main()
        self.assertIsInstance(erro.exception.__cause__, ImportError)
        self.assertIn("Django indisponível", str(erro.exception.__cause__))
