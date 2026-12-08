"""Contrato da busca, comum a todos os algoritmos. Não faz E/S.

O padrão é literal, distingue maiúsculas de minúsculas, não é vazio e não contém
quebras de linha. Cada texto é pesquisado de forma independente e todas as
ocorrências são devolvidas, inclusive as sobrepostas.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional


class PadraoInvalido(ValueError):
    pass


class CorpusIndisponivel(Exception):
    """A cópia local de um repositório não pode ser percorrida."""


@dataclass(frozen=True)
class Arquivo:
    """Um arquivo do corpus: ``texto`` quando pesquisável, ``ignorado`` caso contrário."""

    caminho: str
    texto: Optional[str] = None
    ignorado: Optional[str] = None


@dataclass(frozen=True)
class ResultadoBusca:
    posicoes: List[int]  # índices iniciais (base 0), em ordem crescente
    comparacoes: int  # comparações entre caracteres feitas nesta busca


def validar_padrao(padrao: str):
    if not padrao:
        raise PadraoInvalido("o padrão não pode ser vazio")
    for caractere in padrao:
        if caractere == "\n" or caractere == "\r":
            raise PadraoInvalido("o padrão não pode conter quebras de linha")


class Algoritmo(ABC):
    """Um padrão já pré-processado, reutilizável em qualquer número de textos.

    O pré-processamento acontece uma única vez, na construção; ``buscar`` não
    altera o objeto, de modo que nenhum estado passa de um texto para outro.
    """

    nome: str

    def __init__(self, padrao: str):
        validar_padrao(padrao)
        self.padrao = padrao
        self.comparacoes_preprocessamento = 0
        self.preprocessar()

    def preprocessar(self):
        """Etapa opcional, anterior a qualquer busca."""

    @abstractmethod
    def buscar(self, texto: str) -> ResultadoBusca:
        """Localiza todas as ocorrências do padrão em ``texto``."""
