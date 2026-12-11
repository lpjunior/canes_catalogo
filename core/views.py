from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models.deletion import ProtectedError
from django.http import HttpRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from .forms.auth_forms import CadastrarUsuarioForm
from .forms.categoria_forms import CategoriaForm
from .forms.pedido_forms import PedidoForm
from .forms.produto_forms import ProdutoForm
from .models import Categoria, Pedido, Produto
from .services import calcular_indicadores_pedidos, resumir_catalogo


def inicio(request: HttpRequest):
    contexto = {"titulo": "CANES | Início", "descricao": "Bem-vindo ao catálogo CANES!"}

    template = "core/index.html"

    return render(request, template, contexto)

@login_required
def catalogo(request: HttpRequest):
    categoria_texto = request.GET.get("categoria", "")
    categoria_selecionada = None
    produtos_qs = Produto.objects.order_by("nome")

    if ( # Verifica se a categoria é válida. limita o tamanho da string para evitar ataques de injeção de SQL e garante que a categoria seja um número inteiro válido.
        categoria_texto.isascii() # verifica se a string contém apenas caracteres ASCII
        and categoria_texto.isdigit() # verifica se a string contém apenas dígitos
        and len(categoria_texto) <= 18 # verifica se a string tem no máximo 18 caracteres
    ):
        categoria_selecionada = int(categoria_texto)
        produtos_qs = produtos_qs.filter(categoria=categoria_selecionada)

    produtos = list(
        produtos_qs.values("id", "nome", "preco", "estoque", "categoria__nome")
    )

    contexto = resumir_catalogo(produtos)
    contexto["titulo"] = "Catálogo CANES"
    contexto["categorias"] = Categoria.objects.order_by("nome")
    contexto["categoria_selecionada"] = categoria_selecionada
    
    return render(request, "core/catalogo.html", contexto)

@login_required
@require_POST # decorator que garante que a view só aceite requisições do tipo POST, caso contrário retorna um erro 405 Method Not Allowed.
def cadastrar_categoria(request: HttpRequest):
    form = CategoriaForm(request.POST)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors}, status=400)

    categoria = form.save()
    return JsonResponse(
        {"categoria": {"id": categoria.pk, "nome": categoria.nome}},
        status=201,
    )

@login_required
def pedidos(request: HttpRequest):
    lista_pedidos = list(
        Pedido.objects.filter(excluido_em__isnull=True).order_by("numero").values(
            "id", "numero", "cliente", "produto__nome", "preco_unitario", "quantidade", "situacao"
        )
    )

    contexto = {
        "titulo": "Painel de pedidos",
        "descricao": "Acompanhe os pedidos dos clientes, suas situações e os valores de cada compra.",
        "pedidos": lista_pedidos,
        **calcular_indicadores_pedidos(lista_pedidos),
    }
    
    return render(request, "core/pedidos.html", contexto)

@login_required
@require_http_methods(["GET", "POST"])
def cadastrar_pedido(request: HttpRequest):
    if request.method == "POST":
        form = PedidoForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("pedidos")
    else:
        form = PedidoForm()

    contexto = {
        "titulo": "Cadastrar Pedido",
        "descricao": "Preencha os campos para cadastrar um pedido na CANES.",
        "form": form,
        "texto_botao": "Salvar pedido",
    }
    return render(request, "core/formulario_pedido.html", contexto)

@login_required
@require_http_methods(["GET", "POST"])
def editar_pedido(request: HttpRequest, pedido_id: int):
    pedido = get_object_or_404(Pedido, pk=pedido_id, excluido_em__isnull=True)
    if request.method == "POST":
        form = PedidoForm(request.POST, instance=pedido)
        if form.is_valid():
            form.save()
            return redirect("pedidos")
    else:
        form = PedidoForm(instance=pedido)

    contexto = {
        "titulo": f"Editar Pedido - {pedido.numero}",
        "descricao": "Atualize os dados do pedido na CANES.",
        "form": form,
        "texto_botao": "Salvar alterações",
    }
    return render(request, "core/formulario_pedido.html", contexto)


@login_required
@require_http_methods(["GET", "POST"])
def excluir_pedido(request: HttpRequest, pedido_id: int):
    pedido = get_object_or_404(Pedido, pk=pedido_id, excluido_em__isnull=True)
    if request.method == "POST":
        pedido.excluido_em = timezone.now()
        pedido.save(update_fields=["excluido_em"])
        return redirect("pedidos")

    contexto = {
        "titulo": f"Excluir Pedido - {pedido.numero}",
        "pedido": pedido,
    }
    return render(request, "core/confirmar_exclusao_pedido.html", contexto)


@login_required
def cadastrar_produto(request: HttpRequest):

    if request.method == "POST":
        form = ProdutoForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect("catalogo")
    else:
        form = ProdutoForm()

    contexto = {
        "titulo": "Cadastrar Produto",
        "form": form,
        "texto_botao": "Salvar produto",
        "categoria_form": CategoriaForm(auto_id="categoria_%s"),
        "descricao": "Preencha os campos para adicionar um produto ao catálogo da CANES."
    }

    return render(request, "core/formulario_produto.html", contexto)


@login_required
def editar_produto(request: HttpRequest, produto_id: int):
    produto = get_object_or_404(Produto, pk=produto_id)

    if request.method == "POST":
        form = ProdutoForm(request.POST, instance=produto)

        if form.is_valid():
            form.save()
            return redirect("catalogo")
    else:
        form = ProdutoForm(instance=produto)

    contexto = {
        "titulo": f"Editar Produto - {produto.nome}",
        "form": form,
        "texto_botao": "Salvar alterações",
        "descricao": "Preencha os campos para editar o produto no catálogo da CANES.",
        "categoria_form": CategoriaForm(auto_id="categoria_%s"),
    }

    return render(request, "core/formulario_produto.html", contexto)


@login_required
def excluir_produto(request: HttpRequest, produto_id: int):
    produto = get_object_or_404(Produto, pk=produto_id)
    erro = None

    if request.method == "POST":
        try:
            produto.delete()
        except ProtectedError:
            erro = "Este produto possui pedidos vinculados e não pode ser excluído, para preservar o histórico."
        else:
            return redirect("catalogo")

    contexto = {
        "titulo": f"Excluir Produto - {produto.nome}",
        "produto": produto,
        "erro": erro,
    }

    return render(request, "core/confirmar_exclusao.html", contexto)

@require_http_methods(["GET", "POST"])
def cadastrar_usuario(request: HttpRequest):
    if request.user.is_authenticated:
        return redirect("inicio")

    formulario = CadastrarUsuarioForm(
        request.POST if request.method == "POST" else None
    )
    
    if request.method == "POST" and formulario.is_valid():
        formulario.save()

        messages.success(
            request, 
            "Usuário cadastrado com sucesso! Faça login para continuar."
        )

        return redirect("login")

    contexto = {
        "titulo": "Criar conta",
        "form": formulario,
        "texto_botao": "Cadastrar",
        "descricao": "Preencha os campos para criar uma nova conta de usuário.",
    }

    return render(request, "core/cadastrar_usuario.html", contexto)


def vitrine(request: HttpRequest):
    """Exibe a vitrine de produtos para usuários não autenticados."""
    categoria_texto = request.GET.get("categoria", "")
    categoria_selecionada = None
    produtos_qs = Produto.objects.order_by("nome")

    if(
        categoria_texto.isascii()
        and categoria_texto.isdigit()
        and len(categoria_texto) <= 18
    ):
        categoria_selecionada = int(categoria_texto)
        produtos_qs = produtos_qs.filter(categoria=categoria_selecionada)

    produtos = list(
        produtos_qs.values("id", "nome", "preco", "estoque", "categoria__nome")
    )

    # todo: substituir a imagem padrão por uma imagem real do produto, caso exista. Por enquanto, todas as imagens são substituídas por uma imagem padrão.
    for produto in produtos:
        produto["imagem"] = "core/img/img_prd_default.png"

    contexto = resumir_catalogo(produtos)
    contexto.update({
        "titulo": "Vitrine CANES",
        "categorias": Categoria.objects.order_by("nome"),
        "categoria_selecionada": categoria_selecionada,
    })

    return render(request, "core/vitrine.html", contexto)
