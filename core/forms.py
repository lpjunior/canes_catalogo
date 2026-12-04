from decimal import Decimal
from unicodedata import normalize

from django import forms

from .models import Categoria, Pedido, Produto


class CategoriaForm(forms.ModelForm):
    def clean_nome(self):
        nome = self.cleaned_data["nome"]
        nome_comparacao = normalize("NFC", nome).casefold()
        categorias = Categoria.objects.exclude(pk=self.instance.pk)
        # A comparação sem distinção de caixa do SQLite não cobre letras acentuadas.
        if any(
            normalize("NFC", existente).casefold() == nome_comparacao
            for existente in categorias.values_list("nome", flat=True).iterator()
        ):
            raise forms.ValidationError(
                self.fields["nome"].error_messages["unique"], code="unique"
            )
        return nome

    class Meta:
        model = Categoria
        fields = ["nome"]
        labels = {"nome": "Nome da categoria"}
        widgets = {
            "nome": forms.TextInput(attrs={
                "class": "form-control",
                "autofocus": True,
                "aria-describedby": "erros-categoria",
            }),
        }
        error_messages = {
            "nome": {
                "required": "Informe o nome da categoria.",
                "unique": "A categoria já existe.",
            },
        }


class ProdutoForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["categoria"].queryset = Categoria.objects.order_by("nome")

    class Meta:
        model = Produto
        fields = ["nome", "preco", "estoque", "categoria"]

        labels = {
            "nome": "Nome do Produto",
            "preco": "Preço Unitário",
            "estoque": "Quantidade em Estoque",
            "categoria": "Categoria"
        }

        widgets = {
            "nome": forms.TextInput(attrs={"class": "form-control"}),
            "preco": forms.NumberInput(attrs={"class": "form-control", "min": "0.01", "step": "0.01"}),
            "estoque": forms.NumberInput(attrs={"class": "form-control", "min": "0", "step": "1"}),
            "categoria": forms.Select(attrs={"class": "form-control"})
        }

    def clean_preco(self):
        preco = self.cleaned_data["preco"]
        
        if preco <= Decimal("0.00"):
            raise forms.ValidationError("O preço unitário deve ser um valor positivo.")
        
        return preco


class PedidoForm(forms.ModelForm):
    class Meta:
        model = Pedido
        fields = ["numero", "cliente", "produto", "preco_unitario", "quantidade", "situacao"]
        labels = {
            "numero": "Número do pedido",
            "cliente": "Cliente",
            "produto": "Produto",
            "preco_unitario": "Preço unitário",
            "quantidade": "Quantidade",
            "situacao": "Situação",
        }
        widgets = {
            "numero": forms.TextInput(attrs={"class": "form-control"}),
            "cliente": forms.TextInput(attrs={"class": "form-control"}),
            "produto": forms.Select(attrs={"class": "form-control"}),
            "preco_unitario": forms.NumberInput(
                attrs={"class": "form-control", "min": "0.01", "step": "0.01"}
            ),
            "quantidade": forms.NumberInput(
                attrs={"class": "form-control", "min": "1", "step": "1"}
            ),
            "situacao": forms.Select(attrs={"class": "form-control"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["produto"].queryset = Produto.objects.order_by("nome")

    def clean_preco_unitario(self):
        preco = self.cleaned_data["preco_unitario"]
        if preco <= Decimal("0.00"):
            raise forms.ValidationError("O preço unitário deve ser um valor positivo.")
        return preco

    def clean_quantidade(self):
        quantidade = self.cleaned_data["quantidade"]
        if quantidade < 1:
            raise forms.ValidationError("A quantidade deve ser maior que zero.")
        return quantidade
