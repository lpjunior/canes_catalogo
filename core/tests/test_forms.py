from decimal import Decimal

from django.test import TestCase

from core.forms import PedidoForm, ProdutoForm
from core.models import Pedido, Produto


class ProdutoFormTests(TestCase):
    def dados_produto(self, **alteracoes):
        return {"nome": "  Teclado  ", "preco": "89.90", "estoque": "0", **alteracoes}

    def test_formulario_normaliza_nome_e_converte_valores(self):
        form = ProdutoForm(data=self.dados_produto())
        self.assertTrue(form.is_valid(), form.errors.as_text())
        self.assertEqual(form.cleaned_data["nome"], "Teclado")
        self.assertEqual(form.cleaned_data["preco"], Decimal("89.90"))
        self.assertEqual(form.cleaned_data["estoque"], 0)
        produto = form.save()
        produto.refresh_from_db()
        self.assertEqual(produto.preco, Decimal("89.90"))
        self.assertIsNone(produto.categoria)

    def test_campos_invalidos_nao_salvam_produto(self):
        casos = (
            ("nome", ""), ("nome", "   "), ("nome", "a" * 121),
            ("preco", ""), ("preco", "0"), ("preco", "-0.01"),
            ("preco", "abc"), ("preco", "1.001"), ("preco", "100000000.00"),
            ("estoque", ""), ("estoque", "-1"), ("estoque", "1.5"),
        )
        for campo, valor in casos:
            with self.subTest(campo=campo, valor=valor):
                form = ProdutoForm(data=self.dados_produto(**{campo: valor}))
                self.assertFalse(form.is_valid())
                self.assertIn(campo, form.errors)
        self.assertFalse(Produto.objects.exists())

    def test_limites_validos_de_nome_e_preco(self):
        for preco in ("0.01", "99999999.99"):
            with self.subTest(preco=preco):
                form = ProdutoForm(data=self.dados_produto(nome="a" * 120, preco=preco))
                self.assertTrue(form.is_valid(), form.errors.as_text())
                self.assertEqual(form.cleaned_data["preco"], Decimal(preco))


class PedidoFormTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.produto = Produto.objects.create(nome="Teclado", preco="99.90")

    def dados_pedido(self, **alteracoes):
        return {
            "numero": "PED-001", "cliente": "  Ana  ", "produto": self.produto.pk,
            "preco_unitario": "89.90", "quantidade": "2", "situacao": "PENDENTE",
            **alteracoes,
        }

    def test_salva_pedido_com_valores_convertidos_e_produto_existente(self):
        form = PedidoForm(data=self.dados_pedido())
        self.assertTrue(form.is_valid(), form.errors.as_text())
        self.assertEqual(form.cleaned_data["cliente"], "Ana")
        self.assertEqual(form.cleaned_data["produto"], self.produto)
        self.assertEqual(form.cleaned_data["quantidade"], 2)
        pedido = form.save()
        self.assertEqual(pedido.preco_unitario, Decimal("89.90"))
        self.assertEqual(pedido.produto_id, self.produto.pk)

    def test_campos_invalidos_nao_salvam_pedido(self):
        casos = (
            ("numero", ""), ("numero", "a" * 21), ("cliente", "   "),
            ("cliente", "a" * 121), ("produto", ""), ("produto", "999999"),
            ("preco_unitario", "0"), ("preco_unitario", "-1"),
            ("preco_unitario", "abc"), ("preco_unitario", "1.001"),
            ("quantidade", "0"), ("quantidade", "-1"), ("quantidade", "1.5"),
            ("situacao", "INVALIDA"),
        )
        for campo, valor in casos:
            with self.subTest(campo=campo, valor=valor):
                form = PedidoForm(data=self.dados_pedido(**{campo: valor}))
                self.assertFalse(form.is_valid())
                self.assertIn(campo, form.errors)
        self.assertFalse(Pedido.objects.exists())

    def test_numero_unico_sem_bloquear_edicao_do_proprio_pedido(self):
        pedido = Pedido.objects.create(
            numero="PED-001", cliente="Ana", produto=self.produto, preco_unitario="89.90",
        )
        duplicado = PedidoForm(data=self.dados_pedido())
        self.assertFalse(duplicado.is_valid())
        self.assertIn("numero", duplicado.errors)
        edicao = PedidoForm(data=self.dados_pedido(quantidade="3"), instance=pedido)
        self.assertTrue(edicao.is_valid(), edicao.errors.as_text())
        self.assertEqual(edicao.save().pk, pedido.pk)
        self.assertEqual(Pedido.objects.count(), 1)

    def test_produtos_do_seletor_sao_ordenados_por_nome(self):
        Produto.objects.create(nome="Adaptador", preco="10.00")
        self.assertEqual(
            list(PedidoForm().fields["produto"].queryset.values_list("nome", flat=True)),
            ["Adaptador", "Teclado"],
        )
