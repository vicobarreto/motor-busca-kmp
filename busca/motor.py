"""Aplica um padrão pré-processado a todo o corpus e agrega os resultados.

Não lê arquivos, não executa Git e não imprime: recebe o corpus já como objetos
``Arquivo`` e entrega as ocorrências a um callback.
"""

from collections import Counter
from dataclasses import dataclass, field
from typing import Callable, Iterable, List, Optional, Tuple

from .contrato import Algoritmo, Arquivo, CorpusIndisponivel
from .posicoes import localizar


@dataclass(frozen=True)
class Ocorrencia:
    repositorio: str
    caminho: str
    linha: int
    coluna: int
    conteudo: str


@dataclass
class ResumoRepositorio:
    identificador: str
    ocorrencias: int = 0
    pesquisados: int = 0
    ignorados: Counter = field(default_factory=Counter)  # motivo -> quantidade
    erro: Optional[str] = None


@dataclass
class Resumo:
    comparacoes_preprocessamento: int
    comparacoes_busca: int = 0
    repositorios: List[ResumoRepositorio] = field(default_factory=list)

    @property
    def ocorrencias(self) -> int:
        return sum(r.ocorrencias for r in self.repositorios)

    @property
    def pesquisados(self) -> int:
        return sum(r.pesquisados for r in self.repositorios)

    @property
    def ignorados(self) -> Counter:
        return sum((r.ignorados for r in self.repositorios), Counter())


def pesquisar(
    algoritmo: Algoritmo,
    corpus: Iterable[Tuple[str, Iterable[Arquivo]]],
    ao_encontrar: Callable[[List[Ocorrencia]], None],
) -> Resumo:
    """``ao_encontrar`` é chamado uma vez para cada arquivo que tem ocorrências."""
    resumo = Resumo(algoritmo.comparacoes_preprocessamento)
    for identificador, arquivos in corpus:
        repositorio = ResumoRepositorio(identificador)
        resumo.repositorios.append(repositorio)
        try:
            for arquivo in arquivos:
                if arquivo.texto is None:
                    repositorio.ignorados[arquivo.ignorado] += 1
                    continue
                resultado = algoritmo.buscar(arquivo.texto)
                repositorio.pesquisados += 1
                resumo.comparacoes_busca += resultado.comparacoes
                if resultado.posicoes:
                    repositorio.ocorrencias += len(resultado.posicoes)
                    ao_encontrar([
                        Ocorrencia(identificador, arquivo.caminho, l.linha, l.coluna, l.conteudo)
                        for l in localizar(arquivo.texto, resultado.posicoes)
                    ])
        except CorpusIndisponivel as erro:
            repositorio.erro = str(erro)
    return resumo
