from unicodedata import normalize

from django import forms

from core.models import Categoria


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