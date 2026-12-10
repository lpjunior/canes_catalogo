from decimal import Decimal

from django import forms

from core.models import Categoria, Produto


class ProdutoForm(forms.ModelForm):
    categoria = forms.ModelChoiceField(
        queryset=Categoria.objects.order_by("nome"),
        label="Categoria",
        widget=forms.Select(attrs={"class": "form-control"})
    )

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