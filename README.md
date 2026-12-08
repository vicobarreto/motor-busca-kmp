# Motor de busca em código-fonte de múltiplos repositórios

Atividade prática de Algoritmos e Estruturas de Dados (UFRPE, Departamento de Computação):
algoritmo de Knuth–Morris–Pratt (KMP).

## Contexto e objetivo

Uma versão elementar da busca de código de plataformas como o GitHub: a ferramenta localiza
**todas** as ocorrências de uma cadeia de caracteres em um conjunto de repositórios públicos
mantidos localmente.

O objetivo central é implementar o KMP e compará-lo experimentalmente com o algoritmo
ingênuo. Não há indexação, classificação por relevância nem busca semântica.

**Relatório técnico** ([PDF](docs/relatorio.pdf) ou [Markdown](docs/relatorio.md)): solução,
análise de complexidade, metodologia, resultados e discussão.

## Requisitos

- Python 3.10 ou superior
- Git no `PATH`

Não há dependências externas.

## Instalação

```bash
git clone https://github.com/vicobarreto/motor-busca-kmp
cd motor-busca-kmp
python -m venv .venv
source .venv/bin/activate        # Windows (PowerShell): .venv\Scripts\Activate.ps1
pip install -e .
```

Sem instalar, use `python -m busca` no lugar de `busca`, a partir da raiz do projeto.

## Execução

```bash
busca add https://github.com/pallets/flask
busca add https://github.com/psf/requests
busca list
busca search "import os" --algorithm kmp
busca search "import os" --algorithm naive
```

Saída de uma busca:

```text
org/demo:exemplo.txt:1:1: ABABABA
org/demo:exemplo.txt:1:3: ABABABA
org/demo:exemplo.txt:1:5: ABABABA
Total exemplo.txt: 3
Total org/demo: 3
Total geral: 3
Arquivos pesquisados: 1
Arquivos ignorados: 0
Comparações [kmp]: pré-processamento=2 busca=9
```

- O padrão é literal e distingue maiúsculas de minúsculas. Para um padrão que começa com `-`,
  use `busca search --algorithm kmp -- "-x"`.
- Só `add` usa a rede. O cadastro e os clones ficam em `~/.busca-codigo`; altere com a variável
  `BUSCA_HOME` ou com `busca --home <pasta> ...`.
- Código de saída: `0` em consultas válidas (mesmo sem ocorrências) e `1` em erros.

## Testes

```bash
python -m unittest discover -s tests -v
```

Não usam a Internet.

## Experimentos

```bash
python experimentos/executar.py
```

Na primeira execução, obtém os repositórios nos commits abaixo (cerca de 4,56 milhões de
caracteres pesquisáveis) e regrava tabelas, CSVs e gráficos em `experimentos/resultados`.
Os clones não fazem parte da entrega.

| Repositório | Commit |
|---|---|
| <https://github.com/psf/requests> | `76dfda3dbbe33933fa68700320ad889a3b97aa6a` |
| <https://github.com/pallets/flask> | `49943b5a94413a530761350f04e896f76e8d620e` |
| <https://github.com/pallets/click> | `08b803cf32ceb2ae6a772c62d5da42757a897d44` |

## Estrutura

```text
busca/
  algoritmos/     ingênuo e KMP (só lógica de busca)
  contrato.py     regras comuns da busca
  motor.py        percorre o corpus e agrega resultados
  posicoes.py     índice -> linha, coluna e conteúdo
  apresentacao.py formatação da saída
  corpus.py       seleção e leitura dos arquivos
  git.py          comandos Git
  cadastro.py     registro persistente
  aquisicao.py    clone + registro
  cli.py          linha de comando
tests/            testes automatizados
experimentos/     scripts de reprodução e resultados
docs/             relatório técnico
```

## Histórico de commits

Os commits seguem os títulos e subtítulos do enunciado:

1. Contexto e objetivo
2. Especificação funcional, e o subtítulo *Aquisição e organização do corpus*
3. Contrato da busca, e o subtítulo *Exemplo de saída*
4. Requisitos algorítmicos
5. Análise de complexidade
6. Avaliação experimental
7. Testes de correção
8. Entrega
