from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import Client, TestCase
from django.urls import reverse

from core.models import Pedido, Produto


class ProdutoModelTests(TestCase):
    def test_estoque_inicial_e_representacao_textual(self):
        produto = Produto.objects.create(nome="Teclado", preco=Decimal("89.90"))
        produto.refresh_from_db()
        self.assertEqual(produto.estoque, 0)
        self.assertEqual(str(produto), "Teclado - R$ 89.90 - Estoque: 0")

    def test_validacao_do_model_rejeita_nome_longo_preco_excessivo_e_estoque_negativo(self):
        for campo, valor in (("nome", "a" * 121), ("preco", "100000000.00"), ("estoque", -1)):
            with self.subTest(campo=campo):
                dados = {"nome": "Teclado", "preco": Decimal("89.90"), "estoque": 2}
                dados[campo] = valor
                with self.assertRaises(ValidationError) as erro:
                    Produto(**dados).full_clean()
                self.assertIn(campo, erro.exception.message_dict)
        self.assertFalse(Produto.objects.exists())


class ProdutoViewsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.produto = Produto.objects.create(nome="Teclado", preco="89.90", estoque=5)

    def test_get_cadastro_nao_persiste_produto(self):
        response = self.client.get(reverse("cadastrar_produto"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/formulario_produto.html")
        self.assertFalse(response.context["form"].is_bound)
        self.assertContains(response, "Salvar produto")
        self.assertEqual(Produto.objects.count(), 1)

    def test_cadastro_normaliza_nome_e_preserva_decimais(self):
        response = self.client.post(reverse("cadastrar_produto"), {
            "nome": "  Câmera  ", "preco": "0.10", "estoque": "3",
        })
        self.assertRedirects(response, reverse("catalogo"))
        produto = Produto.objects.get(nome="Câmera")
        self.assertEqual(produto.preco, Decimal("0.10"))
        self.assertEqual(produto.estoque, 3)

    def test_cadastro_invalido_exibe_erros_sem_persistir(self):
        response = self.client.post(reverse("cadastrar_produto"), {
            "nome": "Inválido", "preco": "0", "estoque": "-1",
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("preco", response.context["form"].errors)
        self.assertIn("estoque", response.context["form"].errors)
        self.assertContains(response, "Inválido")
        self.assertEqual(Produto.objects.count(), 1)

    def test_edicao_atualiza_dados_sem_criar_outro_produto(self):
        url = reverse("editar_produto", args=[self.produto.pk])
        response = self.client.get(url)
        self.assertEqual(response.context["form"].instance.pk, self.produto.pk)
        self.assertContains(response, "Salvar alterações")
        response = self.client.post(url, {
            "nome": "Teclado Mecânico", "preco": "99.90", "estoque": "7",
        })
        self.assertRedirects(response, reverse("catalogo"))
        self.produto.refresh_from_db()
        self.assertEqual(self.produto.nome, "Teclado Mecânico")
        self.assertEqual(self.produto.preco, Decimal("99.90"))
        self.assertEqual(self.produto.estoque, 7)
        self.assertEqual(Produto.objects.count(), 1)

    def test_get_exclusao_confirma_sem_apagar_e_avisa_sobre_pedidos(self):
        vinculado = Produto.objects.create(nome="Com pedido", preco="10.00")
        Pedido.objects.create(
            numero="PED-001", cliente="Ana", produto=vinculado, preco_unitario="10.00",
        )
        for produto in (self.produto, vinculado):
            with self.subTest(produto=produto.pk):
                response = self.client.get(reverse("excluir_produto", args=[produto.pk]))
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, "core/confirmar_exclusao.html")
                self.assertContains(response, produto.nome)
                self.assertContains(response, 'name="csrfmiddlewaretoken"')
                self.assertIsNone(response.context["erro"])
                if produto == vinculado:
                    self.assertContains(response, "não pode ser excluído")
                    self.assertNotContains(response, "Confirmar exclusão</button>")
                else:
                    self.assertContains(response, "Confirmar exclusão</button>")
        self.assertEqual(Produto.objects.count(), 2)
        self.assertEqual(Pedido.objects.count(), 1)

    def test_exclusao_exige_csrf_e_aceita_confirmacao_valida(self):
        client = Client(enforce_csrf_checks=True)
        url = reverse("excluir_produto", args=[self.produto.pk])
        self.assertEqual(client.post(url).status_code, 403)
        self.assertTrue(Produto.objects.filter(pk=self.produto.pk).exists())
        client.get(url)
        response = client.post(url, HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value)
        self.assertRedirects(response, reverse("catalogo"))
        self.assertFalse(Produto.objects.filter(pk=self.produto.pk).exists())

    def test_cadastro_e_edicao_exigem_csrf(self):
        client = Client(enforce_csrf_checks=True)
        for url in (reverse("cadastrar_produto"), reverse("editar_produto", args=[self.produto.pk])):
            with self.subTest(url=url):
                response = client.post(url, {"nome": "Alterado", "preco": "1.00", "estoque": "1"})
                self.assertEqual(response.status_code, 403)
        self.produto.refresh_from_db()
        self.assertEqual(self.produto.nome, "Teclado")
        self.assertEqual(Produto.objects.count(), 1)

    def test_produto_inexistente_retorna_404_na_edicao_e_exclusao(self):
        for nome in ("editar_produto", "excluir_produto"):
            for metodo in (self.client.get, self.client.post):
                with self.subTest(nome=nome, metodo=metodo.__name__):
                    self.assertEqual(metodo(reverse(nome, args=[999999])).status_code, 404)
        self.assertEqual(Produto.objects.count(), 1)
