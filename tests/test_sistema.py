"""Corpus, cadastro, agregação e linha de comando, sem acesso à Internet."""

import contextlib
import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from busca import cli, git
from busca.algoritmos import ALGORITMOS, BuscaKMP
from busca.aquisicao import adicionar
from busca.cadastro import Cadastro, ErroCadastro, interpretar_url
from busca.contrato import Arquivo
from busca.corpus import arquivos_versionados
from busca.motor import pesquisar
from busca.posicoes import localizar


def _git(pasta, *argumentos, entrada=None):
    return subprocess.run(
        ["git", "-c", "user.name=teste", "-c", "user.email=teste@exemplo.invalid",
         "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false", *argumentos],
        cwd=pasta, input=entrada, capture_output=True, check=True,
    ).stdout


def criar_repositorio(pasta: Path, arquivos: dict):
    pasta.mkdir(parents=True, exist_ok=True)
    _git(pasta, "init", "--quiet")
    for caminho, conteudo in arquivos.items():
        destino = pasta / caminho
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(conteudo)
    _git(pasta, "add", "--all")
    _git(pasta, "commit", "--quiet", "-m", "inicial")


class TestLinhaEColuna(unittest.TestCase):
    def test_colunas_em_caracteres_unicode(self):
        texto = "primeira\r\n  ação: é!\r\n🙂é"
        obtido = [(l.linha, l.coluna, l.conteudo) for l in localizar(texto, [0, 17, 22 + 1])]
        self.assertEqual(obtido, [(1, 1, "primeira"), (2, 8, "  ação: é!"), (3, 2, "🙂é")])


class TestAgregacao(unittest.TestCase):
    def test_arquivos_e_repositorios_distintos(self):
        corpus = [
            ("org/um", [
                Arquivo("a.txt", "xxAB"),  # "AB" + "A" não pode atravessar a fronteira
                Arquivo("b.txt", "Axx"),
                Arquivo("c.txt", "ABABA\nABA"),
                Arquivo("logo.png", ignorado="binário"),
            ]),
            ("org/dois", [Arquivo("a.txt", "nada")]),
            ("org/tres", [Arquivo("d.txt", "ABA")]),
        ]
        for nome, classe in ALGORITMOS.items():
            with self.subTest(algoritmo=nome):
                encontradas = []
                resumo = pesquisar(classe("ABA"), corpus, encontradas.extend)
                self.assertEqual(
                    [(o.repositorio, o.caminho, o.linha, o.coluna) for o in encontradas],
                    [("org/um", "c.txt", 1, 1), ("org/um", "c.txt", 1, 3),
                     ("org/um", "c.txt", 2, 1), ("org/tres", "d.txt", 1, 1)],
                )
                self.assertEqual([r.ocorrencias for r in resumo.repositorios], [3, 0, 1])
                self.assertEqual(resumo.ocorrencias, 4)
                self.assertEqual(resumo.pesquisados, 5)
                self.assertEqual(resumo.ignorados, {"binário": 1})

    def test_tabela_de_prefixos_calculada_uma_vez_por_consulta(self):
        corpus = [(f"org/{r}", [Arquivo(f"{i}.txt", "abab") for i in range(5)]) for r in range(3)]
        original = BuscaKMP.preprocessar
        with mock.patch.object(BuscaKMP, "preprocessar", autospec=True, side_effect=original) as espiao:
            resumo = pesquisar(BuscaKMP("ab"), corpus, lambda _: None)
        self.assertEqual(espiao.call_count, 1)
        self.assertEqual(resumo.ocorrencias, 30)
        self.assertEqual(resumo.comparacoes_preprocessamento, 1)


class TestCorpus(unittest.TestCase):
    def setUp(self):
        temporario = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temporario.cleanup)
        self.pasta = Path(temporario.name)

    def test_selecao_de_arquivos(self):
        raiz = self.pasta / "repo"
        criar_repositorio(raiz, {
            "texto.py": b"import os\n",
            "com_bom.txt": b"\xef\xbb\xbfimport os\n",
            "sub/acentos.md": "ação\n".encode("utf-8"),
            "imagem.bin": b"\x00\x01import os",
            "latin1.txt": "ação".encode("latin-1"),
        })
        # Link simbólico registrado direto no índice: funciona também no Windows.
        blob = _git(raiz, "hash-object", "-w", "--stdin", entrada=b"texto.py").decode().strip()
        _git(raiz, "update-index", "--add", "--cacheinfo", f"120000,{blob},atalho")
        (raiz / "atalho").write_bytes(b"texto.py")
        (raiz / "nao_versionado.txt").write_bytes(b"import os\n")

        arquivos = {a.caminho: a for a in arquivos_versionados(raiz)}

        self.assertEqual(
            set(arquivos),
            {"texto.py", "com_bom.txt", "sub/acentos.md", "imagem.bin", "latin1.txt", "atalho"},
        )
        self.assertEqual(arquivos["com_bom.txt"].texto, "import os\n")
        self.assertEqual(arquivos["sub/acentos.md"].texto, "ação\n")
        self.assertEqual(arquivos["imagem.bin"].ignorado, "binário")
        self.assertEqual(arquivos["latin1.txt"].ignorado, "não é UTF-8")
        self.assertEqual(arquivos["atalho"].ignorado, "link simbólico")

    def test_arquivo_ilegivel_e_contabilizado(self):
        raiz = self.pasta / "repo"
        criar_repositorio(raiz, {"some.txt": b"x", "fica.txt": b"x"})
        (raiz / "some.txt").unlink()
        arquivos = {a.caminho: a for a in arquivos_versionados(raiz)}
        self.assertEqual(arquivos["some.txt"].ignorado, "erro de leitura")
        self.assertEqual(arquivos["fica.txt"].texto, "x")


class TestCadastro(unittest.TestCase):
    def setUp(self):
        temporario = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temporario.cleanup)
        self.cadastro = Cadastro(Path(temporario.name))
        self.chamadas = 0

    def clonar_falso(self, url, destino):
        self.chamadas += 1
        criar_repositorio(destino, {"exemplo.txt": b"ABABABA\n"})

    def executar(self, *argumentos):
        saida, erros = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(erros):
            codigo = cli.main(["--home", str(self.cadastro.dados), *argumentos])
        return codigo, saida.getvalue(), erros.getvalue()

    def test_urls(self):
        self.assertEqual(
            interpretar_url("https://github.com/psf/requests.git/"),
            ("psf/requests", "https://github.com/psf/requests"),
        )
        for url in ("git@github.com:psf/requests.git", "http://github.com/a/b",
                    "https://gitlab.com/a/b", "https://github.com/a",
                    "https://github.com/a/..", "https://github.com/a/b/tree/main"):
            with self.subTest(url=url), self.assertRaises(ErroCadastro):
                interpretar_url(url)

    def test_cadastro_persiste_e_rejeita_duplicata(self):
        adicionar(self.cadastro, "https://github.com/org/demo", clonar=self.clonar_falso)
        with self.assertRaisesRegex(ErroCadastro, "já cadastrado"):
            adicionar(self.cadastro, "https://github.com/ORG/Demo.git", clonar=self.clonar_falso)
        self.assertEqual(self.chamadas, 1)
        outra_execucao = Cadastro(self.cadastro.dados)
        self.assertEqual([r.identificador for r in outra_execucao.listar()], ["org/demo"])

    def test_falha_de_clonagem_preserva_o_cadastro(self):
        adicionar(self.cadastro, "https://github.com/org/demo", clonar=self.clonar_falso)
        antes = self.cadastro.arquivo.read_bytes()

        def falhar(url, destino):
            destino.mkdir()
            (destino / "pela_metade").write_text("x")
            raise git.ErroGit("repositório não encontrado")

        with self.assertRaisesRegex(ErroCadastro, "não encontrado"):
            adicionar(self.cadastro, "https://github.com/org/outro", clonar=falhar)
        self.assertEqual(self.cadastro.arquivo.read_bytes(), antes)
        self.assertEqual([p.name for p in self.cadastro.repos.iterdir()], ["org__demo"])

    def test_busca_nao_clona_e_reproduz_o_exemplo_do_enunciado(self):
        adicionar(self.cadastro, "https://github.com/org/demo", clonar=self.clonar_falso)
        for algoritmo in ALGORITMOS:
            with self.subTest(algoritmo=algoritmo), mock.patch.object(git, "clonar") as clonar:
                codigo, saida, _ = self.executar("search", "ABA", "--algorithm", algoritmo)
                clonar.assert_not_called()
                self.assertEqual(codigo, 0)
                self.assertEqual(saida.splitlines()[:8], [
                    "org/demo:exemplo.txt:1:1: ABABABA",
                    "org/demo:exemplo.txt:1:3: ABABABA",
                    "org/demo:exemplo.txt:1:5: ABABABA",
                    "Total exemplo.txt: 3",
                    "Total org/demo: 3",
                    "Total geral: 3",
                    "Arquivos pesquisados: 1",
                    "Arquivos ignorados: 0",
                ])

    def test_consulta_sem_ocorrencias_e_valida_e_padrao_vazio_e_rejeitado(self):
        adicionar(self.cadastro, "https://github.com/org/demo", clonar=self.clonar_falso)
        codigo, saida, _ = self.executar("search", "zzz")
        self.assertEqual(codigo, 0)
        self.assertIn("Total org/demo: 0", saida)
        codigo, saida, erros = self.executar("search", "")
        self.assertEqual((codigo, saida), (1, ""))
        self.assertIn("vazio", erros)

    def test_clone_apagado_nao_interrompe_a_busca(self):
        adicionar(self.cadastro, "https://github.com/org/um", clonar=self.clonar_falso)
        adicionar(self.cadastro, "https://github.com/org/dois", clonar=self.clonar_falso)
        git.remover_diretorio(self.cadastro.repos / "org__um")
        codigo, saida, _ = self.executar("search", "ABA")
        self.assertEqual(codigo, 1)
        self.assertIn("Total org/um: 0 (indisponível", saida)
        self.assertIn("Total org/dois: 3", saida)


if __name__ == "__main__":
    unittest.main()
