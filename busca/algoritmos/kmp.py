"""Algoritmo de Knuth–Morris–Pratt."""

from ..contrato import Algoritmo, ResultadoBusca


class BuscaKMP(Algoritmo):
    """A tabela de prefixos é calculada na construção e reutilizada em todos os textos.

    ``prefixos[q]`` é o comprimento da maior borda de ``padrao[0..q]``, isto é, do
    maior prefixo próprio desse trecho que também é sufixo dele.
    """

    nome = "kmp"

    def preprocessar(self):
        padrao = self.padrao
        prefixos = [0] * len(padrao)
        comparacoes = 0
        k = 0  # comprimento da borda corrente
        for q in range(1, len(padrao)):
            while True:
                comparacoes += 1
                if padrao[k] == padrao[q]:
                    k += 1
                    break
                if k == 0:
                    break
                k = prefixos[k - 1]
            prefixos[q] = k
        self.prefixos = tuple(prefixos)
        self.comparacoes_preprocessamento = comparacoes

    def buscar(self, texto: str) -> ResultadoBusca:
        padrao = self.padrao
        prefixos = self.prefixos
        m = len(padrao)
        posicoes = []
        comparacoes = 0
        j = 0  # caracteres do padrão já casados; local, zera a cada texto
        for i, caractere in enumerate(texto):
            while True:
                comparacoes += 1
                if padrao[j] == caractere:
                    j += 1
                    break
                if j == 0:
                    break
                j = prefixos[j - 1]  # o índice do texto nunca retrocede
            if j == m:
                posicoes.append(i - m + 1)
                j = prefixos[m - 1]  # permite ocorrências sobrepostas
        return ResultadoBusca(posicoes, comparacoes)
