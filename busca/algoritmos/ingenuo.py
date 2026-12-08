"""Busca ingênua: testa todos os alinhamentos possíveis do padrão."""

from ..contrato import Algoritmo, ResultadoBusca


class BuscaIngenua(Algoritmo):
    """Não há pré-processamento: nenhuma comparação antes da busca."""

    nome = "naive"

    def buscar(self, texto: str) -> ResultadoBusca:
        padrao = self.padrao
        m = len(padrao)
        posicoes = []
        comparacoes = 0
        for inicio in range(len(texto) - m + 1):
            j = 0
            while j < m:
                comparacoes += 1
                if texto[inicio + j] != padrao[j]:
                    break
                j += 1
            if j == m:
                posicoes.append(inicio)
        return ResultadoBusca(posicoes, comparacoes)
