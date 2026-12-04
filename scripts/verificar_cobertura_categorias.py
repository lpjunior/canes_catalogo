"""Confere 100% de linhas e ramificações no escopo Python de categorias.

O relatório completo continua incluindo o restante de core. Este recorte não
mede JavaScript, templates, CSS ou a implementação interna do Django.
"""

import argparse
import ast
import json
from pathlib import Path


RAIZ = Path(__file__).resolve().parent.parent
ESCOPO = {
    "core/models.py": ("Categoria", "Produto.categoria"),
    "core/forms.py": ("CategoriaForm", "ProdutoForm"),
    "core/views.py": (
        "catalogo", "cadastrar_categoria", "cadastrar_produto", "editar_produto",
    ),
    "core/services.py": ("calcular_valor_em_estoque", "resumir_catalogo"),
}


def linhas_do_escopo(arquivo, nomes):
    arvore = ast.parse((RAIZ / arquivo).read_text(encoding="utf-8"))
    linhas = set()
    for nome in nomes:
        no = arvore
        for parte in nome.split("."):
            candidatos = []
            for filho in no.body:
                if getattr(filho, "name", None) == parte:
                    candidatos.append(filho)
                elif isinstance(filho, ast.Assign):
                    if any(isinstance(alvo, ast.Name) and alvo.id == parte for alvo in filho.targets):
                        candidatos.append(filho)
            if len(candidatos) != 1:
                raise ValueError(f"Escopo não encontrado ou ambíguo: {arquivo}:{nome}")
            no = candidatos[0]
        inicio = min([no.lineno] + [d.lineno for d in getattr(no, "decorator_list", [])])
        linhas.update(range(inicio, no.end_lineno + 1))
    return linhas


def verificar(relatorio):
    if not relatorio["meta"]["branch_coverage"]:
        raise ValueError("Gere o relatório com medição de ramificações habilitada.")
    arquivos = {nome.replace("\\", "/"): dados for nome, dados in relatorio["files"].items()}
    total_linhas = 0
    total_ramos = 0
    falhou = False
    for arquivo, nomes in ESCOPO.items():
        dados = arquivos[arquivo]
        escopo = linhas_do_escopo(arquivo, nomes)
        executadas = set(dados["executed_lines"]) & escopo
        pendentes = set(dados["missing_lines"]) & escopo
        excluidas = set(dados["excluded_lines"]) & escopo
        ramos_executados = [ramo for ramo in dados["executed_branches"] if ramo[0] in escopo]
        ramos_pendentes = [ramo for ramo in dados["missing_branches"] if ramo[0] in escopo]
        quantidade = len(executadas) + len(pendentes)
        ramos = len(ramos_executados) + len(ramos_pendentes)
        print(f"{arquivo}: linhas {len(executadas)}/{quantidade}; ramificações {len(ramos_executados)}/{ramos}")
        if not quantidade or pendentes or ramos_pendentes or excluidas:
            falhou = True
            print(f"  Linhas pendentes: {sorted(pendentes)}; ramos pendentes: {ramos_pendentes}; excluídas: {sorted(excluidas)}")
        total_linhas += quantidade
        total_ramos += ramos
    if falhou:
        print("FALHOU: o escopo de categorias não atingiu 100% sem exclusões.")
        return 1
    print(f"OK: 100% das {total_linhas} linhas e {total_ramos} ramificações do escopo Python de categorias.")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("relatorio", nargs="?", type=Path, default=RAIZ / "coverage-categorias.json")
    args = parser.parse_args()
    raise SystemExit(verificar(json.loads(args.relatorio.read_text(encoding="utf-8"))))
