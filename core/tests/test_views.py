from django.test import SimpleTestCase
from django.urls import resolve, reverse

from core import views


class ViewsGeraisTests(SimpleTestCase):
    def test_inicio_exibe_apresentacao_e_navegacao(self):
        response = self.client.get(reverse("inicio"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/index.html")
        self.assertContains(response, "Bem-vindo à CANES")
        self.assertContains(response, "Bem-vindo ao catálogo CANES!")
        for nome in ("catalogo", "pedidos", "cadastrar_produto", "cadastrar_pedido"):
            with self.subTest(nome=nome):
                self.assertContains(response, reverse(nome))

    def test_rotas_nomeadas_resolvem_views_e_identificadores_corretos(self):
        nomes = (
            "inicio", "catalogo", "pedidos", "cadastrar_categoria",
            "cadastrar_produto", "cadastrar_pedido",
            "editar_produto", "excluir_produto", "editar_pedido", "excluir_pedido",
        )
        for nome in nomes:
            with self.subTest(nome=nome):
                args = [42] if nome.startswith(("editar_", "excluir_")) else []
                rota = resolve(reverse(nome, args=args))
                self.assertEqual(rota.func, getattr(views, nome))
                self.assertEqual(list(rota.kwargs.values()), args)

    def test_pagina_inexistente_retorna_404(self):
        self.assertEqual(self.client.get("/pagina-inexistente/").status_code, 404)

    def test_administracao_exige_login(self):
        response = self.client.get(reverse("admin:index"))
        self.assertRedirects(
            response,
            f'{reverse("admin:login")}?next={reverse("admin:index")}',
            fetch_redirect_response=False,
        )

    def test_views_de_pedidos_rejeitam_metodos_nao_permitidos_antes_de_consultar_banco(self):
        for nome in ("cadastrar_pedido", "editar_pedido", "excluir_pedido"):
            args = [] if nome == "cadastrar_pedido" else [999999]
            for metodo in ("put", "patch", "delete"):
                with self.subTest(nome=nome, metodo=metodo):
                    response = getattr(self.client, metodo)(reverse(nome, args=args))
                    self.assertEqual(response.status_code, 405)
                    self.assertEqual(response.headers["Allow"], "GET, POST")
