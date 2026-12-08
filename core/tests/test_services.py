from copy import deepcopy
from decimal import Decimal

from django.test import SimpleTestCase

from core.services import (
    calcular_indicadores_pedidos,
    calcular_valor_em_estoque,
    resumir_catalogo,
)


class IndicadoresPedidosTests(SimpleTestCase):
    def test_calculo_com_decimais_sem_modificar_os_dados_originais(self):
        pedidos = [
            {"preco_unitario": Decimal("0.10"), "quantidade": 3, "situacao": "PENDENTE"},
            {"preco_unitario": Decimal("12.45"), "quantidade": 2, "situacao": "CONCLUIDO"},
        ]
        originais = deepcopy(pedidos)
        indicadores = calcular_indicadores_pedidos(pedidos)
        self.assertEqual(indicadores["total_pedidos"], 2)
        self.assertEqual(indicadores["pedidos_pendentes"], 1)
        self.assertEqual(indicadores["pedidos_concluidos"], 1)
        self.assertEqual(indicadores["valor_total"], Decimal("25.20"))
        self.assertEqual(indicadores["pedidos"][0]["valor_total"], Decimal("0.30"))
        self.assertEqual(pedidos, originais)
        self.assertIsNot(indicadores["pedidos"][0], pedidos[0])

    def test_lista_vazia(self):
        self.assertEqual(calcular_indicadores_pedidos([]), {
            "pedidos": [], "total_pedidos": 0, "pedidos_pendentes": 0,
            "pedidos_concluidos": 0, "valor_total": Decimal("0.00"),
        })

    def test_situacao_desconhecida_conta_no_total_sem_classificacao_incorreta(self):
        indicadores = calcular_indicadores_pedidos([
            {"preco_unitario": "12.50", "quantidade": 2, "situacao": "EM_ANALISE"},
        ])
        self.assertEqual(indicadores["total_pedidos"], 1)
        self.assertEqual(indicadores["pedidos_pendentes"], 0)
        self.assertEqual(indicadores["pedidos_concluidos"], 0)
        self.assertEqual(indicadores["valor_total"], Decimal("25.00"))


class ResumoCatalogoTests(SimpleTestCase):
    def test_valor_em_estoque_preserva_precisao_decimal(self):
        self.assertEqual(calcular_valor_em_estoque(Decimal("0.10"), 3), Decimal("0.30"))
        self.assertEqual(calcular_valor_em_estoque(Decimal("89.90"), 0), Decimal("0.00"))

    def test_lista_vazia(self):
        self.assertEqual(resumir_catalogo([]), {
            "produtos": [], 
            "quantidade_produtos": 0, 
            "quantidade_total_unidades": 0,
            "quantidade_disponiveis": 0,
            "quantidade_indisponiveis": 0, 
            "valor_total_estoque": Decimal("0.00"),
        })

    def test_resumo_com_estoque_e_esgotado_preserva_dados_e_categorias(self):
        produtos = [
            {"nome": "Mouse", "preco": "0.10", "estoque": 3, "categoria__nome": "Periféricos"},
            {"nome": "Cabo", "preco": Decimal("99.90"), "estoque": 0, "categoria__nome": None},
        ]
        originais = deepcopy(produtos)
        resumo = resumir_catalogo(produtos)
        self.assertEqual(resumo["quantidade_produtos"], 2)
        self.assertEqual(resumo["quantidade_total_unidades"], 3)
        self.assertEqual(resumo["quantidade_disponiveis"], 1)
        self.assertEqual(resumo["quantidade_indisponiveis"], 1)
        self.assertEqual(resumo["valor_total_estoque"], Decimal("0.30"))
        self.assertEqual(resumo["produtos"][0]["valor_em_estoque"], Decimal("0.30"))
        self.assertEqual(resumo["produtos"][0]["categoria__nome"], "Periféricos")
        self.assertIsNone(resumo["produtos"][1]["categoria__nome"])
        self.assertEqual(produtos, originais)
        self.assertIsNot(resumo["produtos"][0], produtos[0])
