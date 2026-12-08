"""Formatação dos resultados, no formato do exemplo de saída do enunciado."""

import sys
from typing import List

from .motor import Ocorrencia, Resumo

# Caracteres de controle (exceto tabulação) vindos de repositórios de terceiros
# poderiam emitir sequências de escape no terminal.
_CONTROLES = {c: "�" for c in [*range(0, 9), *range(10, 32), *range(127, 160)]}


def _seguro(texto: str) -> str:
    return texto.translate(_CONTROLES)


def imprimir_arquivo(ocorrencias: List[Ocorrencia], saida=None):
    """Imprime as ocorrências de um arquivo seguidas do total dele."""
    saida = saida or sys.stdout
    for o in ocorrencias:
        print(
            f"{o.repositorio}:{_seguro(o.caminho)}:{o.linha}:{o.coluna}: {_seguro(o.conteudo)}",
            file=saida,
        )
    print(f"Total {_seguro(ocorrencias[0].caminho)}: {len(ocorrencias)}", file=saida)


def imprimir_resumo(resumo: Resumo, algoritmo: str, saida=None):
    saida = saida or sys.stdout
    for repositorio in resumo.repositorios:
        aviso = f" (indisponível: {repositorio.erro})" if repositorio.erro else ""
        print(f"Total {repositorio.identificador}: {repositorio.ocorrencias}{aviso}", file=saida)
    print(f"Total geral: {resumo.ocorrencias}", file=saida)

    ignorados = resumo.ignorados
    detalhe = ", ".join(f"{motivo}: {n}" for motivo, n in sorted(ignorados.items()))
    print(f"Arquivos pesquisados: {resumo.pesquisados}", file=saida)
    print(
        f"Arquivos ignorados: {sum(ignorados.values())}" + (f" ({detalhe})" if detalhe else ""),
        file=saida,
    )
    print(
        f"Comparações [{algoritmo}]: pré-processamento={resumo.comparacoes_preprocessamento} "
        f"busca={resumo.comparacoes_busca}",
        file=saida,
    )
