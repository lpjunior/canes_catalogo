from django.urls import path
from django.contrib.auth.views import LoginView, LogoutView

from .forms.auth_forms import LoginEmailForm

from . import views

urlpatterns = [
    path(route='', view=views.inicio, name='inicio'),
    path(route='catalogo/', view=views.catalogo, name='catalogo'),
    path(route='pedidos/', view=views.pedidos, name='pedidos'),
    path(route='pedidos/novo/', view=views.cadastrar_pedido, name='cadastrar_pedido'),
    path(route='pedidos/<int:pedido_id>/editar/', view=views.editar_pedido, name='editar_pedido'),
    path(route='pedidos/<int:pedido_id>/excluir/', view=views.excluir_pedido, name='excluir_pedido'),

    path(route='produtos/novo/', view=views.cadastrar_produto, name='cadastrar_produto'),
    path(route='categorias/nova/', view=views.cadastrar_categoria, name='cadastrar_categoria'),
    path(route='produtos/<int:produto_id>/editar/', view=views.editar_produto, name='editar_produto'),
    path(route='produtos/<int:produto_id>/excluir/', view=views.excluir_produto, name='excluir_produto'),

    path(
        route='entrar/', 
         view=LoginView.as_view(
             template_name='core/login.html',
             authentication_form=LoginEmailForm,
             redirect_authenticated_user=True,
             next_page='inicio',
         ),
         name='login'),
    path(route='cadastrar/', view=views.cadastrar_usuario, name='signup'),
    path(route='sair/', 
         view=LogoutView.as_view(next_page='login'), 
         name='logout'),

    path(route='vitrine/', view=views.vitrine, name='vitrine'),
]
