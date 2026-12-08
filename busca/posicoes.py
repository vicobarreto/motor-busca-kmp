"""Conversão de índices do texto em linha, coluna e conteúdo da linha."""

from dataclasses import dataclass
from typing import Iterable, Iterator


@dataclass(frozen=True)
class Localizacao:
    linha: int  # a partir de 1
    coluna: int  # a partir de 1, em caracteres Unicode (code points)
    conteudo: str


def localizar(texto: str, posicoes: Iterable[int]) -> Iterator[Localizacao]:
    """``posicoes`` deve estar em ordem crescente. Custo O(n + z) mais o das linhas.

    Apenas ``\\n`` separa linhas; o ``\\r`` de um final CRLF não é exibido.
    """
    inicios = [0]
    for indice, caractere in enumerate(texto):
        if caractere == "\n":
            inicios.append(indice + 1)

    linha = 0
    linha_extraida = None
    conteudo = ""
    for posicao in posicoes:
        while linha + 1 < len(inicios) and inicios[linha + 1] <= posicao:
            linha += 1
        if linha != linha_extraida:
            fim = inicios[linha + 1] - 1 if linha + 1 < len(inicios) else len(texto)
            conteudo = texto[inicios[linha]:fim]
            if conteudo and conteudo[-1] == "\r":
                conteudo = conteudo[:-1]
            linha_extraida = linha
        yield Localizacao(linha + 1, posicao - inicios[linha] + 1, conteudo)
