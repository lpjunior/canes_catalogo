from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse


@override_settings(ALLOWED_HOSTS=['testserver', '127.0.0.1', 'localhost'])
class AutenticacaoTests(TestCase):
    senha = 'Senha-QA!94-Acesso'

    def dados(self, **alteracoes):
        dados = dict(first_name='Maria', last_name='Silva', username='maria@example.com',
                     password1=self.senha, password2=self.senha)
        dados.update(alteracoes)
        return dados

    def criar_usuario(self):
        return get_user_model().objects.create_user(
            username='maria@example.com', email='maria@example.com', password=self.senha)

    def test_paginas_e_campos_acessiveis(self):
        for rota, template in [('login', 'core/login.html'), ('signup', 'core/cadastrar_usuario.html')]:
            resposta = self.client.get(reverse(rota))
            self.assertEqual(resposta.status_code, 200)
            self.assertTemplateUsed(resposta, template)
            self.assertContains(resposta, 'csrfmiddlewaretoken')
            self.assertContains(resposta, 'formulario-autenticacao')
            for campo in resposta.context['form']:
                self.assertContains(resposta, f'for="{campo.id_for_label}"')
                if campo.help_text:
                    self.assertContains(resposta, f'id="{campo.auto_id}_helptext"')

    def test_campos_obrigatorios_preservados(self):
        for rota in ['login', 'signup']:
            resposta = self.client.post(reverse(rota), {})
            self.assertEqual(resposta.status_code, 200)
            self.assertTrue(resposta.context['form'].errors)
            self.assertContains(resposta, 'role="alert"')

    def test_cadastro_login_redirecionamento_e_logout(self):
        resposta = self.client.post(reverse('signup'), self.dados(), follow=True)
        self.assertRedirects(resposta, reverse('login'))
        self.assertContains(resposta, 'Usuário cadastrado com sucesso!')
        usuario = get_user_model().objects.get(username='maria@example.com')
        self.assertTrue(usuario.check_password(self.senha))
        resposta = self.client.post(reverse('login'), {
            'username': 'MARIA@example.com', 'password': self.senha, 'next': reverse('catalogo')})
        self.assertRedirects(resposta, reverse('catalogo'), fetch_redirect_response=False)
        self.assertEqual(str(usuario.pk), self.client.session['_auth_user_id'])
        self.assertRedirects(self.client.get(reverse('signup')), reverse('inicio'))
        self.assertRedirects(self.client.get(reverse('login')), reverse('inicio'))
        self.assertRedirects(self.client.post(reverse('logout')), reverse('login'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_login_invalido_preserva_email_e_next(self):
        resposta = self.client.post(reverse('login'), {
            'username': 'maria@example.com', 'password': 'incorreta', 'next': '/catalogo/'})
        self.assertContains(resposta, 'value="maria@example.com"')
        self.assertContains(resposta, 'name="next" value="/catalogo/"')
        self.assertTrue(resposta.context['form'].non_field_errors())
        self.assertNotContains(resposta, 'value="incorreta"')

    def test_cadastro_duplicado_e_senhas_divergentes(self):
        self.criar_usuario()
        for dados, campo in [(self.dados(username='MARIA@example.com'), 'username'),
                             (self.dados(username='outra@example.com', password2='outra-senha'), 'password2')]:
            resposta = self.client.post(reverse('signup'), dados)
            self.assertIn(campo, resposta.context['form'].errors)
            self.assertContains(resposta, 'value="Maria"')
            self.assertNotContains(resposta, f'value="{self.senha}"')
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_next_externo_nao_redireciona_para_outro_site(self):
        self.criar_usuario()
        resposta = self.client.post(reverse('login'), {
            'username': 'maria@example.com', 'password': self.senha, 'next': 'https://example.org/'})
        self.assertRedirects(resposta, reverse('inicio'))

    def test_csrf_obrigatorio(self):
        cliente = Client(enforce_csrf_checks=True)
        for rota in ['login', 'signup']:
            self.assertEqual(cliente.post(reverse(rota), {}).status_code, 403)

    def test_navbar_autenticada_e_logout_com_csrf(self):
        cliente = Client(enforce_csrf_checks=True)
        resposta = cliente.get(reverse('inicio'))
        self.assertNotContains(resposta, 'class="nav-conta"')
        usuario = self.criar_usuario()
        usuario.first_name = 'Maria'
        usuario.save(update_fields=['first_name'])
        cliente.force_login(usuario)
        resposta = cliente.get(reverse('inicio'))
        self.assertContains(resposta, 'Olá, Maria')
        self.assertContains(resposta, f'action="{reverse("logout")}"')
        self.assertContains(resposta, '<button type="submit">Sair</button>')
        self.assertEqual(cliente.post(reverse('logout')).status_code, 403)
        token = cliente.cookies['csrftoken'].value
        resposta = cliente.post(reverse('logout'), {'csrfmiddlewaretoken': token}, follow=True)
        self.assertRedirects(resposta, reverse('login'))
        self.assertNotIn('_auth_user_id', cliente.session)
        self.assertNotContains(resposta, 'class="nav-conta"')

    def test_navbar_respeita_estado_de_autenticacao(self):
        for rota in ['login', 'signup']:
            resposta = self.client.get(reverse(rota))
            nav = resposta.content.decode().split('<nav ', 1)[1].split('</nav>', 1)[0]
            self.assertIn(f'href="{reverse("vitrine")}"', nav)
            self.assertIn(f'href="{reverse("login")}"', nav)
            self.assertIn(f'href="{reverse("signup")}"', nav)
            self.assertIn('aria-current="page"', nav)
            for destino in ['catalogo', 'cadastrar_produto', 'cadastrar_pedido', 'logout']:
                self.assertNotIn(f'="{reverse(destino)}"', nav)
        self.client.force_login(self.criar_usuario())
        resposta = self.client.get(reverse('inicio'))
        nav = resposta.content.decode().split('<nav ', 1)[1].split('</nav>', 1)[0]
        for destino in ['catalogo', 'cadastrar_produto', 'cadastrar_pedido', 'logout']:
            self.assertIn(f'="{reverse(destino)}"', nav)
        self.assertNotIn(f'href="{reverse("login")}"', nav)
        self.assertNotIn(f'href="{reverse("signup")}"', nav)

    def test_permanecer_logado_apenas_indicado(self):
        resposta = self.client.get(reverse('login'))
        self.assertContains(resposta, 'Permanecer logado')
        self.assertContains(resposta, 'Em breve.')
        self.assertContains(resposta, 'aria-describedby="ajuda-permanecer-logado" disabled')
        self.assertNotContains(self.client.get(reverse('signup')), 'Permanecer logado')
