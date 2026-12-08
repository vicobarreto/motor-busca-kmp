"""Reproduz os experimentos: python experimentos/executar.py

Reconstrói o corpus a partir de ``corpus.json`` (precisa de Internet apenas na
primeira vez) e grava CSVs, tabelas e gráficos em ``experimentos/resultados``.
Só contagens de comparações são medidas; não há medição de tempo.
"""

import csv
import hashlib
import json
import sys
from pathlib import Path

PASTA = Path(__file__).resolve().parent
sys.path.insert(0, str(PASTA.parent))

from busca import git  # noqa: E402
from busca.algoritmos import ALGORITMOS  # noqa: E402
from busca.cadastro import interpretar_url  # noqa: E402
from busca.corpus import arquivos_versionados  # noqa: E402
from busca.motor import pesquisar  # noqa: E402
from graficos import gerar_graficos  # noqa: E402

CLONES = PASTA / "_corpus"
SAIDA = PASTA / "resultados"
FRACOES = (0.2, 0.4, 0.6, 0.8, 1.0)
COMPRIMENTOS = (1, 2, 4, 8, 16, 32, 64)

# Série 1: N varia, padrão fixo. Frequentes, raro e ausente, comprimentos distintos.
PADROES_SERIE_N = {
    "self": "self",
    "16 espaços": " " * 16,
    "NotImplementedError": "NotImplementedError",
    "return ¤ (ausente)": "return ¤",
}

# Série 2: m varia, corpus fixo. Cada família é uma função m -> padrão.
_LICENCA = "THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS"
_CODIGO = "        self.name = name if name is not None else self.__class__.__name__"
FAMILIAS_SERIE_M = {
    "indentação": lambda m: " " * m,
    "frase de licença": lambda m: _LICENCA[:m],
    "ausente": lambda m: _CODIGO[:m - 1] + "¤",  # "¤" não ocorre no corpus
}


def preparar_corpus():
    """Devolve [(identificador, url, commit, [Arquivo])] nos commits registrados."""
    repositorios = []
    for item in json.loads((PASTA / "corpus.json").read_text(encoding="utf-8")):
        identificador, url = interpretar_url(item["url"])
        destino = CLONES / identificador.replace("/", "__")
        if not (destino / ".git").is_dir() or git.commit_atual(destino) != item["commit"]:
            print(f"obtendo {identificador} @ {item['commit'][:12]}")
            git.remover_diretorio(destino)
            git.obter_commit(url, item["commit"], destino)
        arquivos = list(arquivos_versionados(destino))
        repositorios.append((identificador, url, item["commit"], arquivos))
    return repositorios


def subconjunto(repositorios, fracao):
    """Subconjuntos aninhados com cerca de ``fracao`` de N.

    Os arquivos são ordenados pelo SHA-256 do nome, uma permutação fixa que mistura
    os três repositórios. A cada degrau de ``FRACOES`` entram, nessa ordem, os que
    ainda cabem no alvo, para que um arquivo muito grande não distorça os tamanhos.
    """
    restantes = [
        (identificador, arquivo)
        for identificador, _, _, arquivos in repositorios
        for arquivo in arquivos
        if arquivo.texto is not None
    ]
    restantes.sort(key=lambda par: hashlib.sha256(f"{par[0]}/{par[1].caminho}".encode()).digest())
    total = sum(len(a.texto) for _, a in restantes)
    escolhidos, acumulado = [], 0
    for degrau in (f for f in FRACOES if f <= fracao):
        sobra = []
        for identificador, arquivo in restantes:
            if acumulado + len(arquivo.texto) <= degrau * total:
                escolhidos.append((identificador, arquivo))
                acumulado += len(arquivo.texto)
            else:
                sobra.append((identificador, arquivo))
        restantes = sobra
    corpus = [
        (identificador, [a for dono, a in escolhidos if dono == identificador])
        for identificador, _, _, _ in repositorios
    ]
    return corpus, len(escolhidos), acumulado


def medir(padrao, corpus):
    """Executa os dois algoritmos e exige o mesmo conjunto de ocorrências."""
    medidas, conjuntos = {}, {}
    for nome, classe in ALGORITMOS.items():
        encontradas = []
        resumo = pesquisar(
            classe(padrao),
            corpus,
            lambda ocorrencias: encontradas.extend(
                (o.repositorio, o.caminho, o.linha, o.coluna) for o in ocorrencias
            ),
        )
        medidas[nome] = resumo
        conjuntos[nome] = encontradas
    if conjuntos["kmp"] != conjuntos["naive"]:
        raise AssertionError(f"os algoritmos divergiram para o padrão {padrao!r}")
    digesto = hashlib.sha256(json.dumps(conjuntos["kmp"]).encode()).hexdigest()[:16]
    return medidas, digesto


def registrar(linhas, serie, familia, padrao, corpus, arquivos, n):
    medidas, digesto = medir(padrao, corpus)
    for nome, resumo in medidas.items():
        linhas.append({
            "serie": serie,
            "familia": familia,
            "padrao": json.dumps(padrao, ensure_ascii=False),
            "m": len(padrao),
            "arquivos": arquivos,
            "N": n,
            "algoritmo": nome,
            "ocorrencias": resumo.ocorrencias,
            "comp_preprocessamento": resumo.comparacoes_preprocessamento,
            "comp_busca": resumo.comparacoes_busca,
            "comp_total": resumo.comparacoes_preprocessamento + resumo.comparacoes_busca,
            "sha256_ocorrencias": digesto,
        })
    print(f"[{serie}] {familia:<20} m={len(padrao):<3} N={n:<8} "
          f"z={medidas['kmp'].ocorrencias:<7} ingênuo={medidas['naive'].comparacoes_busca:<9} "
          f"kmp={medidas['kmp'].comparacoes_busca}")


def gravar_csv(nome, linhas):
    with open(SAIDA / nome, "w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=linhas[0].keys(), lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(linhas)


def milhar(numero):
    return f"{numero:,}".replace(",", ".")


def tabelas(corpus_info, linhas):
    partes = ["### Corpus", "",
              "| Repositório | Commit | Arquivos pesquisados | Ignorados | Caracteres |",
              "|---|---|---:|---:|---:|"]
    for c in corpus_info:
        partes.append(f"| [{c['repositorio']}]({c['url']}) | `{c['commit']}` | "
                      f"{c['arquivos_pesquisados']} | {c['arquivos_ignorados']} | "
                      f"{milhar(c['caracteres'])} |")
    total = {chave: sum(c[chave] for c in corpus_info)
             for chave in ("arquivos_pesquisados", "arquivos_ignorados", "caracteres")}
    partes.append(f"| **Total** | | **{total['arquivos_pesquisados']}** | "
                  f"**{total['arquivos_ignorados']}** | **{milhar(total['caracteres'])}** |")

    for serie, titulo in (("N", "Série 1 — variando o tamanho do corpus"),
                          ("m", "Série 2 — variando o comprimento do padrão")):
        partes += ["", f"### {titulo}", "",
                   "Pré = comparações no pré-processamento (no ingênuo é sempre 0).", "",
                   "| Padrão / família | m | Arquivos | N | Ocorrências | Pré KMP | "
                   "Busca KMP | Busca ingênuo | Ingênuo ÷ KMP (totais) |",
                   "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        pares = {}
        for linha in linhas:
            if linha["serie"] == serie:
                chave = (linha["familia"], linha["m"], linha["N"])
                pares.setdefault(chave, {})[linha["algoritmo"]] = linha
        for (familia, m, n), par in pares.items():
            kmp, ingenuo = par["kmp"], par["naive"]
            razao = f"{ingenuo['comp_total'] / kmp['comp_total']:.4f}".replace(".", ",")
            partes.append(
                f"| {familia} | {m} | {kmp['arquivos']} | {milhar(n)} | "
                f"{milhar(kmp['ocorrencias'])} | {milhar(kmp['comp_preprocessamento'])} | "
                f"{milhar(kmp['comp_busca'])} | {milhar(ingenuo['comp_busca'])} | {razao} |")
    (SAIDA / "tabelas.md").write_text("\n".join(partes) + "\n", encoding="utf-8", newline="\n")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    SAIDA.mkdir(exist_ok=True)
    repositorios = preparar_corpus()
    corpus_info = [{
        "repositorio": identificador,
        "url": url,
        "commit": commit,
        "arquivos_pesquisados": sum(a.texto is not None for a in arquivos),
        "arquivos_ignorados": sum(a.texto is None for a in arquivos),
        "caracteres": sum(len(a.texto) for a in arquivos if a.texto is not None),
    } for identificador, url, commit, arquivos in repositorios]
    gravar_csv("corpus.csv", corpus_info)

    linhas = []
    for fracao in FRACOES:
        corpus, arquivos, n = subconjunto(repositorios, fracao)
        for familia, padrao in PADROES_SERIE_N.items():
            registrar(linhas, "N", familia, padrao, corpus, arquivos, n)

    corpus, arquivos, n = subconjunto(repositorios, 1.0)
    for familia, gerar in FAMILIAS_SERIE_M.items():
        for m in COMPRIMENTOS:
            registrar(linhas, "m", familia, gerar(m), corpus, arquivos, n)

    gravar_csv("resultados.csv", linhas)
    tabelas(corpus_info, linhas)
    gerar_graficos(linhas, SAIDA)
    print(f"\nOcorrências idênticas em todas as configurações. Resultados em {SAIDA}")


if __name__ == "__main__":
    main()
