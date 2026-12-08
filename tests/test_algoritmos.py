"""Correção dos algoritmos, com resultados esperados explícitos."""

import random
import unittest

from busca.algoritmos import ALGORITMOS, BuscaIngenua, BuscaKMP
from busca.contrato import PadraoInvalido

# (situação, padrão, texto, posições esperadas em base 0)
CASOS = [
    ("texto vazio", "a", "", []),
    ("padrão maior que o texto", "abcd", "abc", []),
    ("padrão igual ao texto", "abc", "abc", [0]),
    ("um caractere", "a", "banana", [1, 3, 5]),
    ("sobrepostas do enunciado", "ABA", "ABABABA", [0, 2, 4]),
    ("sobrepostas de um só caractere", "aaa", "aaaaa", [0, 1, 2]),
    ("falha parcial com prefixo repetido", "aaab", "aaaaaab", [3]),
    ("prefixo e sufixo repetidos", "abcabd", "abcabcabdabcabd", [3, 9]),
    ("recuo em mais de um nível", "aabaaa", "aabaabaaa", [3]),
    ("ausente", "xyz", "abcabcabc", []),
    ("diferença de caixa", "Abc", "abc ABC aBc", []),
    ("espaços e pontuação", "a b.", "a b. ab. a  b. a b.", [0, 15]),
    ("metacaracteres são literais", ".*", "abc .* ..", [4]),
    ("acentos", "ção", "ação e coração; cao", [1, 11]),
    # é precomposto (U+00E9) não casa com "e" seguido do acento combinante (U+0301)
    ("sem normalização Unicode", "é", "é é", [3]),
    ("fora do plano básico", "🙂a", "x🙂a🙂🙂a", [1, 4]),
    ("padrão no fim do texto", "fim", "o fim", [2]),
]


class TestOcorrencias(unittest.TestCase):
    def test_resultados_esperados_nos_dois_algoritmos(self):
        for situacao, padrao, texto, esperado in CASOS:
            for nome, classe in ALGORITMOS.items():
                with self.subTest(situacao=situacao, algoritmo=nome):
                    self.assertEqual(classe(padrao).buscar(texto).posicoes, esperado)

    def test_padrao_vazio_ou_com_quebra_de_linha_e_rejeitado(self):
        for padrao in ("", "a\nb", "\n", "a\r"):
            for nome, classe in ALGORITMOS.items():
                with self.subTest(padrao=padrao, algoritmo=nome):
                    with self.assertRaises(PadraoInvalido):
                        classe(padrao)

    def test_estado_nao_passa_de_um_texto_para_outro(self):
        for nome, classe in ALGORITMOS.items():
            with self.subTest(algoritmo=nome):
                preparado = classe("abab")
                self.assertEqual(preparado.buscar("xxab").posicoes, [])
                self.assertEqual(preparado.buscar("abxx").posicoes, [])
                self.assertEqual(preparado.buscar("abab").posicoes, [0])
                self.assertEqual(preparado.buscar("abab").posicoes, [0])

    def test_equivalencia_em_entradas_aleatorias(self):
        sorteio = random.Random(2026)
        for _ in range(3000):
            padrao = "".join(sorteio.choices("aab é", k=sorteio.randint(1, 7)))
            texto = "".join(sorteio.choices("aab é\n", k=sorteio.randint(0, 60)))
            esperado = [i for i in range(len(texto)) if texto[i:i + len(padrao)] == padrao]
            for nome, classe in ALGORITMOS.items():
                resultado = classe(padrao).buscar(texto)
                self.assertEqual(resultado.posicoes, esperado, (nome, padrao, texto))


class TestInstrumentacao(unittest.TestCase):
    def test_tabela_de_prefixos(self):
        self.assertEqual(BuscaKMP("a").prefixos, (0,))
        self.assertEqual(BuscaKMP("ababaca").prefixos, (0, 0, 1, 2, 3, 0, 1))
        self.assertEqual(BuscaKMP("aabaaab").prefixos, (0, 1, 0, 1, 2, 2, 3))

    def test_contagem_exata_em_exemplo_pequeno(self):
        kmp, ingenuo = BuscaKMP("aab"), BuscaIngenua("aab")
        self.assertEqual(kmp.comparacoes_preprocessamento, 3)
        self.assertEqual(kmp.buscar("aaaa").comparacoes, 6)
        self.assertEqual(ingenuo.comparacoes_preprocessamento, 0)
        self.assertEqual(ingenuo.buscar("aaaa").comparacoes, 6)

    def test_pior_caso_previsto_na_analise(self):
        n, m = 1000, 20
        padrao, texto = "a" * (m - 1) + "b", "a" * n
        kmp = BuscaKMP(padrao)
        self.assertEqual(kmp.comparacoes_preprocessamento, 2 * m - 3)
        self.assertEqual(kmp.buscar(texto).comparacoes, 2 * n - m + 1)
        self.assertEqual(BuscaIngenua(padrao).buscar(texto).comparacoes, m * (n - m + 1))

    def test_limites_do_kmp_em_entradas_aleatorias(self):
        sorteio = random.Random(7)
        for _ in range(2000):
            padrao = "".join(sorteio.choices("ab", k=sorteio.randint(2, 10)))
            texto = "".join(sorteio.choices("ab", k=sorteio.randint(1, 80)))
            kmp = BuscaKMP(padrao)
            self.assertLessEqual(kmp.comparacoes_preprocessamento, 2 * len(padrao) - 3)
            self.assertTrue(len(texto) <= kmp.buscar(texto).comparacoes <= 2 * len(texto) - 1)

    def test_comparacoes_contadas_coincidem_com_as_efetuadas(self):
        """Caracteres que contam cada teste de (des)igualdade conferem o contador."""
        efetuadas = []

        class Caractere(str):
            def __eq__(self, outro):
                efetuadas.append(1)
                return str.__eq__(self, outro)

            def __ne__(self, outro):
                efetuadas.append(1)
                return str.__ne__(self, outro)

            __hash__ = str.__hash__

        texto = [Caractere(c) for c in "abaababaabaab"]
        for nome, classe in ALGORITMOS.items():
            with self.subTest(algoritmo=nome):
                preparado = classe("abaab")
                efetuadas.clear()
                resultado = preparado.buscar(texto)
                self.assertEqual(resultado.comparacoes, len(efetuadas))


if __name__ == "__main__":
    unittest.main()
