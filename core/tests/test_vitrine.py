from django.contrib.staticfiles import finders
from django.template.loader import render_to_string
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import Categoria, Produto


@override_settings(ALLOWED_HOSTS=['testserver'])
class VitrineTests(TestCase):
    def test_vitrine_publica_exibe_imagem_e_produto(self):
        Produto.objects.create(nome='Teclado', preco='89.90', estoque=3)
        resposta = self.client.get(reverse('vitrine'))
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, 'alt="Teclado"')
        self.assertContains(resposta, '/static/core/img/img_prd_default.png')
        self.assertContains(resposta, 'R$ 89,90')
        self.assertContains(resposta, 'Disponível')
        self.assertTrue(finders.find('core/img/img_prd_default.png'))
        self.assertNotContains(resposta, 'class="acoes-produto"')

    def test_imagem_usa_campo_do_item_e_fallback(self):
        for imagem, esperado in [('core/img/outra.png', 'outra.png'), ('', 'img_prd_default.png')]:
            html = render_to_string('core/vitrine.html', {'produtos': [
                {'nome': 'Monitor', 'preco': '100.00', 'estoque': 0, 'imagem': imagem}],
                'quantidade_produtos': 1})
            self.assertIn('/static/core/img/' + esperado, html)
            self.assertIn('Esgotado', html)

    def test_filtro_selecao_e_estado_vazio(self):
        categoria = Categoria.objects.create(nome='Periféricos')
        outra = Categoria.objects.create(nome='Outros')
        Produto.objects.create(nome='Mouse', preco='49.90', estoque=0, categoria=categoria)
        resposta = self.client.get(reverse('vitrine'), {'categoria': categoria.pk})
        self.assertContains(resposta, 'Mouse')
        self.assertContains(resposta, f'value="{categoria.pk}" selected')
        self.assertContains(resposta, 'Limpar filtro')
        resposta = self.client.get(reverse('vitrine'), {'categoria': outra.pk})
        self.assertContains(resposta, 'Nenhum produto encontrado')
        self.assertNotContains(resposta, '<img src=')
