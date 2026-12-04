from django.db import models


class Categoria(models.Model):
    nome = models.CharField(max_length=80, null=False, unique=True)

    def __str__(self):
        return self.nome
    
class Produto(models.Model):
    nome = models.CharField(max_length=120, null=False)
    preco = models.DecimalField(max_digits=10, decimal_places=2, null=False)
    estoque = models.PositiveIntegerField(default=0)
    categoria = models.ForeignKey(
        Categoria, 
        on_delete=models.PROTECT, # Protege a integridade referencial, impedindo a exclusão de uma categoria que possui produtos associados.
        related_name="produtos",
        null=True,
        blank=True
    )

    def __str__(self):
        return f"{self.nome} - R$ {self.preco} - Estoque: {self.estoque}"

class Pedido(models.Model):
    SITUACAO_CHOICES = [
        ("PENDENTE", "Pendente"),
        ("CONCLUIDO", "Concluído"),
    ]

    numero = models.CharField(max_length=20, unique=True)
    cliente = models.CharField(max_length=120)

    # constraint - restrição de integridade referencial
    produto = models.ForeignKey(Produto, on_delete=models.PROTECT)

    preco_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    quantidade = models.PositiveIntegerField(default=1)
    
    situacao = models.CharField(max_length=20, choices=SITUACAO_CHOICES, default="PENDENTE")
    excluido_em = models.DateTimeField(null=True, blank=True, editable=False, db_index=True)

    def __str__(self):
        return f"Pedido {self.numero} - Cliente: {self.cliente} - Produto: {self.produto.nome} - Situação: {self.situacao}"