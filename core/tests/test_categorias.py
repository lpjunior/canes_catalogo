from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import Client, TestCase
from django.urls import reverse

from core.forms import CategoriaForm, ProdutoForm
from core.models import Categoria, Pedido, Produto
from core.services import resumir_catalogo


class CategoriaModelTests(TestCase):
    def setUp(self):
        self.perifericos = Categoria.objects.create(nome="Periféricos")
        self.computadores = Categoria.objects.create(nome="Computadores")
        self.teclado = Produto.objects.create(
            nome="Teclado", preco=Decimal("89.90"), estoque=5, categoria=self.perifericos
        )
        self.mouse = Produto.objects.create(
            nome="Mouse", preco=Decimal("49.90"), estoque=0, categoria=self.perifericos
        )
        self.notebook = Produto.objects.create(
            nome="Notebook", preco=Decimal("2999.00"), estoque=1,
            categoria=self.computadores,
        )

    def test_varios_produtos_podem_referenciar_a_mesma_categoria(self):
        self.assertEqual(self.perifericos.produtos.count(), 2)
        self.assertEqual(self.teclado.categoria, self.mouse.categoria)

    def test_uma_categoria_nao_e_obrigatoria_nesta_migracao(self):
        sem_categoria = Produto.objects.create(
            nome="Cabo", preco=Decimal("20.00"), estoque=2
        )
        self.assertIsNone(sem_categoria.categoria)

    def test_protect_impede_excluir_categoria_em_uso(self):
        with self.assertRaises(ProtectedError):
            self.perifericos.delete()
        self.assertTrue(Categoria.objects.filter(pk=self.perifericos.pk).exists())
        self.assertEqual(Produto.objects.filter(categoria=self.perifericos).count(), 2)

    def test_categoria_vazia_pode_ser_excluida(self):
        vazia = Categoria.objects.create(nome="Acessórios sem produtos")
        pk = vazia.pk
        vazia.delete()
        self.assertFalse(Categoria.objects.filter(pk=pk).exists())

    def test_model_form_valida_categoria_existente_e_preco(self):
        form = ProdutoForm(data={
            "nome": "Webcam", "preco": "119.90", "estoque": "2",
            "categoria": str(self.perifericos.pk),
        })
        self.assertTrue(form.is_valid(), form.errors.as_text())
        novo = form.save()
        self.assertEqual(novo.categoria, self.perifericos)

        invalido = ProdutoForm(data={
            "nome": "Webcam", "preco": "0", "estoque": "2",
            "categoria": str(self.perifericos.pk),
        })
        self.assertFalse(invalido.is_valid())
        self.assertIn("preco", invalido.errors)

        categoria_falsa = ProdutoForm(data={
            "nome": "Webcam", "preco": "119.90", "estoque": "2",
            "categoria": "999999",
        })
        self.assertFalse(categoria_falsa.is_valid())
        self.assertIn("categoria", categoria_falsa.errors)

    def test_editar_mantem_o_mesmo_id(self):
        id_original = self.notebook.pk
        total_antes = Produto.objects.count()
        form = ProdutoForm(data={
            "nome": "Notebook", "preco": "2899.00", "estoque": "1",
            "categoria": str(self.perifericos.pk),
        }, instance=self.notebook)
        self.assertTrue(form.is_valid(), form.errors.as_text())
        salvo = form.save()
        self.assertEqual(salvo.pk, id_original)
        self.assertEqual(Produto.objects.count(), total_antes)
        self.assertEqual(salvo.categoria, self.perifericos)

    def test_orm_retorna_nome_da_categoria_e_preserva_service(self):
        dados = list(
            Produto.objects.order_by("nome").values(
                "id", "nome", "preco", "estoque", "categoria__nome"
            )
        )
        self.assertEqual(len(dados), 3)
        self.assertIn("categoria__nome", dados[0])
        self.assertIn("id", dados[0])
        resumo = resumir_catalogo(dados)
        self.assertEqual(resumo["quantidade_produtos"], 3)
        self.assertEqual(resumo["quantidade_total_unidades"], 6)
        self.assertEqual(resumo["quantidade_indisponiveis"], 1)
        self.assertEqual(resumo["valor_total_estoque"], Decimal("3448.50"))
        self.assertTrue(all("categoria__nome" in p for p in resumo["produtos"]))
        self.assertNotIn("valor_em_estoque", dados[0])
        self.assertIsNot(resumo["produtos"][0], dados[0])

    def test_reclassificar_produto_preserva_vinculo_e_preco_do_pedido(self):
        pedido = Pedido.objects.create(
            numero="CAN-001", cliente="Ana Silva", produto=self.teclado,
            preco_unitario=Decimal("89.90"), quantidade=1, situacao="PENDENTE",
        )
        self.teclado.categoria = self.computadores
        self.teclado.save(update_fields=["categoria"])
        pedido.refresh_from_db()
        self.assertEqual(pedido.produto_id, self.teclado.pk)
        self.assertEqual(pedido.produto.categoria, self.computadores)
        self.assertEqual(pedido.preco_unitario, Decimal("89.90"))

    def test_representacao_textual_da_categoria(self):
        self.assertEqual(str(self.perifericos), "Periféricos")

    def test_banco_rejeita_nome_duplicado_ou_nulo(self):
        total = Categoria.objects.count()
        for nome in (self.perifericos.nome, None):
            with self.subTest(nome=nome):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    Categoria.objects.create(nome=nome)
        self.assertEqual(Categoria.objects.count(), total)

    def test_validacao_do_model_rejeita_nome_vazio_nulo_e_longo(self):
        for nome, codigo in (("", "blank"), (None, "null"), ("a" * 81, "max_length")):
            with self.subTest(nome=nome):
                with self.assertRaises(ValidationError) as erro:
                    Categoria(nome=nome).full_clean()
                self.assertEqual(erro.exception.error_dict["nome"][0].code, codigo)

    def test_excluir_produto_preserva_categoria_e_outros_produtos(self):
        self.teclado.delete()
        self.assertTrue(Categoria.objects.filter(pk=self.perifericos.pk).exists())
        self.assertEqual(list(self.perifericos.produtos.all()), [self.mouse])


class CategoriaViewsTests(TestCase):
    def setUp(self):
        self.perifericos = Categoria.objects.create(nome="Periféricos")
        self.computadores = Categoria.objects.create(nome="Computadores")
        Produto.objects.create(
            nome="Teclado", preco=Decimal("89.90"), estoque=5,
            categoria=self.perifericos,
        )
        Produto.objects.create(
            nome="Mouse", preco=Decimal("49.90"), estoque=0,
            categoria=self.perifericos,
        )
        Produto.objects.create(
            nome="Notebook", preco=Decimal("2999.00"), estoque=1,
            categoria=self.computadores,
        )

    def test_catalogo_sem_filtro_mostra_tres_produtos(self):
        response = self.client.get(reverse("catalogo"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["quantidade_produtos"], 3)
        self.assertEqual(response.context["quantidade_total_unidades"], 6)
        self.assertIsNone(response.context["categoria_selecionada"])
        self.assertEqual(
            list(response.context["categorias"].values_list("nome", flat=True)),
            ["Computadores", "Periféricos"],
        )
        self.assertEqual(
            [item["nome"] for item in response.context["produtos"]],
            ["Mouse", "Notebook", "Teclado"],
        )

    def test_filtro_categoria_mostra_indicadores_do_subconjunto(self):
        response = self.client.get(
            reverse("catalogo"), {"categoria": str(self.perifericos.pk)}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["quantidade_produtos"], 2)
        self.assertEqual(response.context["quantidade_total_unidades"], 5)
        self.assertEqual(response.context["quantidade_indisponiveis"], 1)
        self.assertEqual(response.context["valor_total_estoque"], Decimal("449.50"))
        self.assertEqual(response.context["categoria_selecionada"], self.perifericos.pk)
        self.assertEqual(
            [item["nome"] for item in response.context["produtos"]], ["Mouse", "Teclado"]
        )
        self.assertNotContains(response, "Notebook")
        self.assertContains(response, "Periféricos")

    def test_filtro_com_id_inexistente_nao_causa_erro(self):
        response = self.client.get(reverse("catalogo"), {"categoria": "999999"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["quantidade_produtos"], 0)
        self.assertEqual(response.context["quantidade_total_unidades"], 0)
        self.assertEqual(response.context["quantidade_indisponiveis"], 0)
        self.assertEqual(response.context["valor_total_estoque"], Decimal("0.00"))
        self.assertEqual(response.context["categoria_selecionada"], 999999)
        self.assertContains(response, "Nenhum produto encontrado")

    def test_filtro_invalido_ignorado(self):
        for categoria in ("", "abc", "-1", "+1", "1.5", " 1 ", "١", "²", "9" * 19):
            with self.subTest(categoria=categoria):
                response = self.client.get(reverse("catalogo"), {"categoria": categoria})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.context["quantidade_produtos"], 3)
                self.assertIsNone(response.context["categoria_selecionada"])

    def test_filtro_aceita_limite_de_18_digitos_sem_erro(self):
        response = self.client.get(reverse("catalogo"), {"categoria": "9" * 18})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["quantidade_produtos"], 0)
        self.assertEqual(response.context["categoria_selecionada"], int("9" * 18))

    def test_categoria_sem_produtos_nao_mostra_produtos_de_outras_categorias(self):
        categoria = Categoria.objects.create(nome="Sem produtos")
        response = self.client.get(reverse("catalogo"), {"categoria": categoria.pk})
        self.assertEqual(response.context["produtos"], [])
        self.assertContains(response, "Nenhum produto encontrado")

    def test_produto_sem_categoria_aparece_apenas_na_listagem_sem_filtro(self):
        Produto.objects.create(nome="Cabo", preco="20.00", estoque=2)
        response = self.client.get(reverse("catalogo"))
        self.assertContains(response, "Cabo")
        self.assertContains(response, "Produto Canes")
        response = self.client.get(reverse("catalogo"), {"categoria": self.perifericos.pk})
        self.assertNotContains(response, "Cabo")

    def test_cadastro_com_categoria_e_redirect(self):
        response = self.client.post(reverse("cadastrar_produto"), {
            "nome": "Webcam", "preco": "120.00", "estoque": "2",
            "categoria": str(self.perifericos.pk),
        })
        self.assertRedirects(response, reverse("catalogo"), fetch_redirect_response=False)
        self.assertEqual(Produto.objects.get(nome="Webcam").categoria, self.perifericos)

    def test_edicao_via_view_nao_duplica_produto(self):
        produto = Produto.objects.get(nome="Teclado")
        quantidade_original = Produto.objects.count()
        response = self.client.post(reverse("editar_produto", args=[produto.pk]), {
            "nome": "Teclado Mecânico", "preco": "99.90", "estoque": "4",
            "categoria": str(self.computadores.pk),
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Produto.objects.count(), quantidade_original)
        produto.refresh_from_db()
        self.assertEqual(produto.nome, "Teclado Mecânico")
        self.assertEqual(produto.categoria, self.computadores)

    def test_cadastro_sem_categoria_e_categoria_invalida(self):
        url = reverse("cadastrar_produto")
        dados = {"nome": "Cabo", "preco": "20.00", "estoque": "2"}
        response = self.client.post(url, dados)
        self.assertRedirects(response, reverse("catalogo"))
        self.assertIsNone(Produto.objects.get(nome="Cabo").categoria)
        total = Produto.objects.count()
        response = self.client.post(url, {**dados, "categoria": "999999"})
        self.assertEqual(response.status_code, 200)
        self.assertFormError(response.context["form"], "categoria", "Faça uma escolha válida. Sua escolha não é uma das disponíveis.")
        self.assertEqual(response.context["form"]["nome"].value(), "Cabo")
        self.assertIsInstance(response.context["categoria_form"], CategoriaForm)
        self.assertEqual(Produto.objects.count(), total)

    def test_edicao_invalida_preserva_categoria_e_dados_do_produto(self):
        produto = Produto.objects.get(nome="Teclado")
        response = self.client.post(reverse("editar_produto", args=[produto.pk]), {
            "nome": "Alterado", "preco": "10.00", "estoque": "1", "categoria": "999999",
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("categoria", response.context["form"].errors)
        self.assertEqual(response.context["form"]["nome"].value(), "Alterado")
        self.assertIsInstance(response.context["categoria_form"], CategoriaForm)
        produto.refresh_from_db()
        self.assertEqual(produto.nome, "Teclado")
        self.assertEqual(produto.preco, Decimal("89.90"))
        self.assertEqual(produto.estoque, 5)
        self.assertEqual(produto.categoria, self.perifericos)

    def test_edicao_permite_remover_categoria(self):
        produto = Produto.objects.get(nome="Teclado")
        response = self.client.post(reverse("editar_produto", args=[produto.pk]), {
            "nome": produto.nome, "preco": "89.90", "estoque": "5", "categoria": "",
        })
        self.assertRedirects(response, reverse("catalogo"))
        produto.refresh_from_db()
        self.assertIsNone(produto.categoria)
        self.assertEqual(Produto.objects.count(), 3)


class CategoriaFormTests(TestCase):
    def test_nome_obrigatorio(self):
        for dados in ({}, {"nome": ""}, {"nome": "   "}):
            with self.subTest(dados=dados):
                form = CategoriaForm(data=dados)
                self.assertFalse(form.is_valid())
                self.assertEqual(form.errors.as_data()["nome"][0].code, "required")
        self.assertFalse(Categoria.objects.exists())

    def test_limite_de_80_caracteres_e_normalizacao_dos_espacos(self):
        nome = "a" * 80
        form = CategoriaForm(data={"nome": f"  {nome}  "})
        self.assertTrue(form.is_valid(), form.errors.as_text())
        categoria = form.save()
        categoria.refresh_from_db()
        self.assertEqual(categoria.nome, nome)
        form = CategoriaForm(data={"nome": "a" * 81})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors.as_data()["nome"][0].code, "max_length")
        self.assertEqual(Categoria.objects.count(), 1)

    def test_nome_duplicado_com_espacos_e_rejeitado(self):
        Categoria.objects.create(nome="Periféricos")
        form = CategoriaForm(data={"nome": "  Periféricos  "})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors.as_data()["nome"][0].code, "unique")
        self.assertEqual(form.errors["nome"], ["A categoria já existe."])
        self.assertEqual(Categoria.objects.count(), 1)

    def test_nome_duplicado_ignora_caixa_inclusive_nos_acentos(self):
        Categoria.objects.create(nome="Acessórios")
        for nome in ("acessórios", "acessórioS", "acessÓrios", "ACESSÓRIOS",
                     "  acessórios  ", "Acesso\u0301rios"):
            with self.subTest(nome=nome):
                form = CategoriaForm(data={"nome": nome})
                self.assertFalse(form.is_valid())
                self.assertEqual(form.errors.as_data()["nome"][0].code, "unique")
                self.assertEqual(form.errors["nome"], ["A categoria já existe."])
        self.assertEqual(Categoria.objects.count(), 1)

    def test_comparacao_preserva_acentos_e_grafia_do_nome_novo(self):
        Categoria.objects.create(nome="Acessórios")
        for nome in ("Acessorios", "Periféricos"):
            with self.subTest(nome=nome):
                form = CategoriaForm(data={"nome": nome})
                self.assertTrue(form.is_valid(), form.errors.as_text())
                self.assertEqual(form.save().nome, nome)

    def test_edicao_ignora_a_propria_categoria_mas_rejeita_outra(self):
        categoria = Categoria.objects.create(nome="ACESSÓRIOS")
        Categoria.objects.create(nome="Periféricos")
        form = CategoriaForm(data={"nome": "Acessórios"}, instance=categoria)
        self.assertTrue(form.is_valid(), form.errors.as_text())
        self.assertEqual(form.save().pk, categoria.pk)
        form = CategoriaForm(data={"nome": "perifÉricos"}, instance=categoria)
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors["nome"], ["A categoria já existe."])


class ProdutoCategoriaFormTests(TestCase):
    def test_categorias_ordenadas_pelo_nome(self):
        Categoria.objects.create(nome="Vestuário")
        Categoria.objects.create(nome="Acessórios")
        form = ProdutoForm()
        self.assertEqual(
            list(form.fields["categoria"].queryset.values_list("nome", flat=True)),
            ["Acessórios", "Vestuário"],
        )

    def test_categoria_opcional_omitida_ou_vazia(self):
        dados = {"nome": "Cabo", "preco": "20.00", "estoque": "2"}
        for extras in ({}, {"categoria": ""}):
            with self.subTest(extras=extras):
                form = ProdutoForm(data={**dados, **extras})
                self.assertTrue(form.is_valid(), form.errors.as_text())
                self.assertIsNone(form.save().categoria)

    def test_categoria_inexistente_ou_nao_numerica_e_rejeitada(self):
        for categoria in ("999999", "abc", "-1"):
            with self.subTest(categoria=categoria):
                form = ProdutoForm(data={
                    "nome": "Cabo", "preco": "20.00", "estoque": "2",
                    "categoria": categoria,
                })
                self.assertFalse(form.is_valid())
                self.assertIn("categoria", form.errors)
        self.assertFalse(Produto.objects.exists())


class CategoriaModalTests(TestCase):
    def test_post_direto_rejeita_variacoes_de_caixa_inclusive_nos_acentos(self):
        categoria = Categoria.objects.create(nome="ACESSÓRIOS")
        for nome in ("Acessórios", "acessórios", "acessórioS", "acessÓrios",
                     "  acessórios  ", "Acesso\u0301rios"):
            with self.subTest(nome=nome):
                response = self.client.post(reverse("cadastrar_categoria"), {"nome": nome})
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json(), {
                    "errors": {"nome": ["A categoria já existe."]},
                })
                self.assertEqual(Categoria.objects.count(), 1)
        categoria.refresh_from_db()
        self.assertEqual(categoria.nome, "ACESSÓRIOS")

    def test_cadastro_retorna_categoria_e_permite_vincular_produto(self):
        response = self.client.post(reverse("cadastrar_categoria"), {"nome": "  Acessórios  "})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.headers["Content-Type"], "application/json")
        self.assertNotIn("Location", response.headers)
        categoria = Categoria.objects.get(nome="Acessórios")
        self.assertEqual(response.json(), {
            "categoria": {"id": categoria.pk, "nome": categoria.nome},
        })
        self.assertFalse(Produto.objects.exists())
        response = self.client.post(reverse("cadastrar_produto"), {
            "nome": "Produto CANES", "preco": "89.90", "estoque": "10",
            "categoria": categoria.pk,
        })
        self.assertRedirects(response, reverse("catalogo"))
        self.assertEqual(Produto.objects.get().categoria_id, categoria.pk)

    def test_rejeita_nome_vazio_longo_e_duplicado_sem_criar_categorias(self):
        Categoria.objects.create(nome="Acessórios")
        for dados in ({}, {"nome": ""}, {"nome": "   "}, {"nome": "a" * 81},
                      {"nome": "Acessórios"}, {"nome": " Acessórios "}):
            with self.subTest(dados=dados):
                response = self.client.post(reverse("cadastrar_categoria"), dados)
                self.assertEqual(response.status_code, 400)
                self.assertIn("nome", response.json()["errors"])
                self.assertTrue(response.json()["errors"]["nome"])
        self.assertEqual(Categoria.objects.count(), 1)

    def test_metodos_diferentes_de_post_nao_criam_categoria(self):
        url = reverse("cadastrar_categoria")
        for metodo in ("get", "head", "put", "patch", "delete", "options"):
            with self.subTest(metodo=metodo):
                response = getattr(self.client, metodo)(url)
                self.assertEqual(response.status_code, 405)
                self.assertEqual(response.headers["Allow"], "POST")
        self.assertFalse(Categoria.objects.exists())

    def test_exige_csrf_e_aceita_token_enviado_pelo_modal(self):
        url = reverse("cadastrar_categoria")
        client = Client(enforce_csrf_checks=True)
        for headers in ({}, {"HTTP_X_CSRFTOKEN": "token-invalido"}):
            with self.subTest(headers=headers):
                self.assertEqual(client.post(url, {"nome": "Acessórios"}, **headers).status_code, 403)
        self.assertFalse(Categoria.objects.exists())
        client.get(reverse("cadastrar_produto"))
        response = client.post(url, {"nome": "Acessórios"},
                               HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Categoria.objects.count(), 1)

    def test_modal_disponivel_no_cadastro_e_na_edicao_sem_ids_duplicados(self):
        categoria = Categoria.objects.create(nome="Periféricos")
        produto = Produto.objects.create(nome="Produto CANES", preco="89.90", estoque=10, categoria=categoria)
        for url in (reverse("cadastrar_produto"), reverse("editar_produto", args=[produto.pk])):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'id="adicionar-categoria"')
                self.assertContains(response, 'id="modal-categoria"')
                self.assertContains(response, 'id="categoria_nome"', count=1)
                self.assertContains(response, 'id="id_nome"', count=1)
                self.assertContains(response, 'name="csrfmiddlewaretoken"', count=2)
                self.assertContains(response, reverse("cadastrar_categoria"))
                self.assertContains(response, 'core/js/formulario_produto.js')
                self.assertContains(response, "Periféricos")
                self.assertIsInstance(response.context["categoria_form"], CategoriaForm)
                self.assertFalse(response.context["categoria_form"].is_bound)
                self.assertFalse(response.context["form"].is_bound)
                if response.context["form"].instance.pk:
                    self.assertEqual(response.context["form"]["categoria"].value(), categoria.pk)
        self.assertEqual(Produto.objects.count(), 1)
