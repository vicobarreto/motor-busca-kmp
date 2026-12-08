# Relatório técnico — Motor de busca em código-fonte de múltiplos repositórios

UFRPE · Departamento de Computação · Algoritmos e Estruturas de Dados

## Descrição da solução

A ferramenta é um programa de linha de comando em Python, sem dependências externas, com três
operações: `add` (clona e cadastra), `list` e `search`.

### Organização

```mermaid
flowchart LR
    CLI[cli] --> AQ[aquisicao] --> GIT[git]
    AQ --> CAD[(cadastro)]
    CLI --> CO[corpus] --> GIT
    CLI --> ALG[algoritmos]
    CLI --> MOT[motor]
    CO -- Arquivo --> MOT
    ALG -- ResultadoBusca --> MOT
    MOT --> POS[posicoes]
    MOT -- Ocorrencia / Resumo --> AP[apresentacao]
```

Os algoritmos recebem apenas cadeias de caracteres: não leem arquivos, não chamam o Git e não
imprimem. Os dois herdam de `Algoritmo`, em que a construção faz o pré-processamento e
`buscar(texto)` devolve as posições e o número de comparações. Trocar de algoritmo é trocar a
classe escolhida em `--algorithm`.

### Decisões sobre o corpus e o contrato

| Questão | Decisão |
|---|---|
| Quais arquivos | itens regulares (modos `100644` e `100755`) de `git ls-files`; submódulos não são arquivos |
| Links simbólicos | identificados pelo modo `120000`, nunca seguidos, contados como ignorados |
| Binários | arquivo com byte nulo |
| Codificação | UTF-8; o BOM inicial é descartado |
| Linhas | separadas por `\n`; o `\r` de um CRLF não é exibido |
| Colunas | em *code points* Unicode, sem normalização |
| Finais de linha no clone | `core.autocrlf=false`, para resultados iguais em qualquer sistema |
| Caracteres de controle na saída | substituídos por `\ufffd` (exceto tabulação), para um repositório não enviar sequências de escape ao terminal |

### Robustez e segurança

- O clone é feito em uma pasta temporária; o repositório só é cadastrado se o clone terminar.
  O cadastro é gravado com substituição atômica.
- Duplicatas são rejeitadas sem distinguir caixa no identificador, como no GitHub.
- Um arquivo ilegível é contado como ignorado, e um clone apagado é relatado sem interromper a
  busca nos demais.
- Nenhum código coletado é executado: hooks ficam desativados, submódulos não são inicializados
  e a ferramenta apenas lê os arquivos.

Nenhuma função de busca de substrings, expressão regular, `grep` ou serviço externo é usada para
localizar ocorrências ou construir a tabela de prefixos. Os algoritmos comparam um caractere por
vez e contam cada comparação.

## Análise de complexidade

### Notação

| Símbolo | Significado |
|---|---|
| $m$ | comprimento do padrão |
| $k$ | número de arquivos pesquisados |
| $n_i$ | comprimento do $i$-ésimo arquivo, em caracteres |
| $N = \sum_{i=1}^{k} n_i$ | comprimento total do corpus |
| $z$ | número total de ocorrências |

Cada arquivo é pesquisado isoladamente, portanto o custo do corpus é a **soma** dos custos
por arquivo, mais o que é pago uma única vez por consulta.

### Busca ingênua

Um arquivo com $n_i \ge m$ tem $n_i - m + 1$ alinhamentos, e cada um exige no máximo $m$
comparações. Arquivos com $n_i < m$ não têm alinhamento algum. Logo, o total de comparações é

```math
C_{ing} \le \sum_{i \,:\, n_i \ge m} m \, (n_i - m + 1) \le mN
```

O limite é atingido: com texto $a^n$ e padrão $a^m$ (ou $a^{m-1}b$), todos os alinhamentos
fazem exatamente $m$ comparações. Contando a iteração pelos arquivos, o **tempo no pior caso
é $O(mN + k)$**. Não há pré-processamento, e a **memória auxiliar é $O(1)$** (dois índices),
sem contar a lista de posições devolvida.

No melhor caso (o primeiro caractere do padrão não ocorre no texto) há uma comparação por
alinhamento, isto é, $\sum \max(0, n_i - m + 1)$, que pode ser **menor** que $N$.

### KMP: pré-processamento

No cálculo da tabela de prefixos, $k$ (a borda corrente) cresce no máximo 1 por posição
$q = 1, \dots, m-1$ e nunca fica negativo. Há três tipos de comparação:

1. igualdade: incrementa $k$ e encerra a posição;
2. desigualdade com $k = 0$: encerra a posição;
3. desigualdade com $k > 0$: reduz $k$ em pelo menos 1.

Cada posição termina em exatamente uma comparação do tipo 1 ou 2, somando $m - 1$. As do
tipo 3 não podem retirar de $k$ mais do que as do tipo 1 colocaram, e na primeira posição
$k = 0$. Portanto, para $m \ge 2$:

```math
m - 1 \le C_{pre} \le 2m - 3
```

O limite superior é atingido por $a^{m-1}b$. Tempo $\Theta(m)$ e **memória $\Theta(m)$** para a tabela.

### KMP: busca

O mesmo argumento vale para $j$, o número de caracteres casados. O índice do texto nunca
retrocede; cada caractere termina em uma igualdade ou em uma desigualdade com $j = 0$, e os
recuos de $j$ são limitados pelos avanços já feitos. Para um arquivo não vazio:

```math
n_i \le C_i \le 2n_i - 1
\qquad\Longrightarrow\qquad
N \le C_{busca} \le 2N
```

Ao completar uma ocorrência, $j$ recebe o valor da última entrada da tabela sem nenhuma
comparação, o que preserva as ocorrências sobrepostas e o limite acima. Esse é um limite de
pior caso **independente de $m$**: com padrão $a^{m-1}b$ em $a^n$ são $2n - m + 1$ comparações,
contra $m(n - m + 1)$ do ingênuo.

### Efeito de reaproveitar a tabela de prefixos

A tabela depende só do padrão. Ela é calculada na construção de `BuscaKMP`, uma vez por
consulta, e usada nos $k$ arquivos de todos os repositórios:

| Estratégia | Tempo do núcleo | Pré-processamento (comparações) |
|---|---|---|
| uma tabela por consulta (implementada) | $O(m + N + k)$ | no máximo $2m - 3$ |
| uma tabela por arquivo | $O(km + N + k)$ | até $k(2m - 3)$ |

Com muitos arquivos pequenos, o termo $km$ pode superar $N$. Reaproveitar a tabela o reduz a
$m$ e mantém a memória auxiliar em $\Theta(m)$, sem crescer com $k$. O estado $j$, ao
contrário, é local a cada arquivo e recomeça em zero, o que impede ocorrências atravessando
a fronteira entre dois arquivos.

### Resumo do núcleo algorítmico (pior caso)

| | Tempo | Memória auxiliar | Comparações |
|---|---|---|---|
| Ingênuo | $O(mN + k)$ | $O(1)$ | até $mN$ |
| KMP | $O(m + N + k)$ | $O(m)$ | até $2m - 3 + 2N$ |

### Custos fora do núcleo algorítmico

Sejam $B$ o total de bytes lidos (inclusive dos arquivos ignorados por serem binários ou não
UTF-8), $f$ o número de arquivos versionados e $\ell_o$ o comprimento da linha que contém a
ocorrência $o$. Estes custos são idênticos para os dois algoritmos.

| Etapa | Tempo | Observação |
|---|---|---|
| Listagem (`git ls-files`) e iteração | $O(f)$ mais o tamanho dos caminhos | $k \le f$ |
| Leitura, detecção de binários e decodificação UTF-8 | $O(B)$ | dominada por E/S |
| Linha e coluna | $O(N + z)$ | só percorre de novo os arquivos com ocorrência: um passe para achar os inícios de linha e um ponteiro que avança junto das posições |
| Apresentação das $z$ ocorrências | $\Theta\left(\sum_{o=1}^{z} (1 + \ell_o)\right)$ | **não é** $O(z)$, pois cada ocorrência repete a linha inteira |
| Totais por repositório | $O(r)$, para $r$ repositórios | |

A apresentação pode ser o termo dominante: um arquivo de uma única linha $a^n$ pesquisado com
o padrão `a` tem $z = n$ e produz saída $\Theta(n^2)$, embora a busca seja linear. Arquivos
minificados aproximam esse cenário.

Em memória, o programa mantém um arquivo por vez: seu texto, os inícios de linha e as
ocorrências dele, que são impressas antes de passar ao próximo. O pico é proporcional ao maior
arquivo (e às ocorrências nele), não a $N$ nem a $z$.

## Metodologia experimental

- **Corpus:** três repositórios públicos reais, em commits fixos (`experimentos/corpus.json`),
  obtidos com `core.autocrlf=false` para que $N$ seja o mesmo em qualquer sistema. Só entram os
  arquivos que a própria ferramenta pesquisa (versionados, regulares, UTF-8).
- **Métrica:** apenas comparações entre caracteres, contadas dentro dos algoritmos. Testes de
  índices não contam; a validação do padrão e a localização de linhas, que não fazem parte de
  nenhum dos algoritmos, também não. Nenhum tempo de execução foi medido.
- **Série 1 (varia $N$):** cinco subconjuntos aninhados com cerca de 20%, 40%, 60%, 80% e 100%
  dos caracteres. Os arquivos seguem uma permutação fixa (SHA-256 do nome), que mistura os três
  repositórios. Padrões: `self` (frequente, $m=4$), 16 espaços (frequente e repetitivo, $m=16$),
  `NotImplementedError` (raro, $m=19$) e `return ¤` (ausente, $m=8$).
- **Série 2 (varia $m$):** corpus completo e $m \in \lbrace 1, 2, 4, 8, 16, 32, 64 \rbrace$ em três famílias:
  *indentação* ($m$ espaços), *frase de licença* (prefixos de
  `THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS`) e *ausente* (os $m-1$
  primeiros caracteres de uma linha de código indentada com 8 espaços, seguidos de `¤`, símbolo
  que não ocorre no corpus).
- **Correção:** em cada uma das 41 configurações, as listas de ocorrências
  (repositório, arquivo, linha, coluna) dos dois algoritmos são comparadas elemento a elemento; o
  script aborta se divergirem. O resumo SHA-256 de cada lista fica em `resultados.csv`.

Para reproduzir: `python experimentos/executar.py`. Dados brutos em
[`experimentos/resultados`](../experimentos/resultados).

## Resultados

![Comparações em função de N](../experimentos/resultados/comparacoes_por_N.svg)

![Comparações em função de m](../experimentos/resultados/comparacoes_por_m.svg)

### Corpus

| Repositório | Commit | Arquivos pesquisados | Ignorados | Caracteres |
|---|---|---:|---:|---:|
| [psf/requests](https://github.com/psf/requests) | `76dfda3dbbe33933fa68700320ad889a3b97aa6a` | 122 | 8 | 1.547.565 |
| [pallets/flask](https://github.com/pallets/flask) | `49943b5a94413a530761350f04e896f76e8d620e` | 231 | 5 | 1.447.282 |
| [pallets/click](https://github.com/pallets/click) | `08b803cf32ceb2ae6a772c62d5da42757a897d44` | 177 | 2 | 1.562.922 |
| **Total** | | **530** | **15** | **4.557.769** |

### Série 1 — variando o tamanho do corpus

Pré = comparações no pré-processamento (no ingênuo é sempre 0).

| Padrão / família | m | Arquivos | N | Ocorrências | Pré KMP | Busca KMP | Busca ingênuo | Ingênuo ÷ KMP (totais) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| self | 4 | 195 | 911.550 | 1.055 | 3 | 949.621 | 957.647 | 1,0084 |
| 16 espaços | 16 | 195 | 911.550 | 2.728 | 15 | 1.091.808 | 1.504.140 | 1,3776 |
| NotImplementedError | 19 | 195 | 911.550 | 5 | 18 | 913.842 | 912.020 | 0,9980 |
| return ¤ (ausente) | 8 | 195 | 911.550 | 0 | 8 | 949.680 | 962.199 | 1,0132 |
| self | 4 | 210 | 1.823.092 | 1.059 | 3 | 1.882.831 | 1.890.911 | 1,0043 |
| 16 espaços | 16 | 210 | 1.823.092 | 2.739 | 15 | 2.021.835 | 2.439.297 | 1,2065 |
| NotImplementedError | 19 | 210 | 1.823.092 | 5 | 18 | 1.825.417 | 1.823.332 | 0,9988 |
| return ¤ (ausente) | 8 | 210 | 1.823.092 | 0 | 8 | 1.873.235 | 1.885.862 | 1,0067 |
| self | 4 | 339 | 2.734.656 | 1.773 | 3 | 2.830.828 | 2.845.619 | 1,0052 |
| 16 espaços | 16 | 339 | 2.734.656 | 4.900 | 15 | 3.079.329 | 3.773.039 | 1,2253 |
| NotImplementedError | 19 | 339 | 2.734.656 | 12 | 18 | 2.738.430 | 2.734.920 | 0,9987 |
| return ¤ (ausente) | 8 | 339 | 2.734.656 | 0 | 8 | 2.816.137 | 2.838.363 | 1,0079 |
| self | 4 | 405 | 3.646.210 | 3.295 | 3 | 3.776.897 | 3.800.643 | 1,0063 |
| 16 espaços | 16 | 405 | 3.646.210 | 8.663 | 15 | 4.149.592 | 5.294.374 | 1,2759 |
| NotImplementedError | 19 | 405 | 3.646.210 | 16 | 18 | 3.651.527 | 3.647.790 | 0,9990 |
| return ¤ (ausente) | 8 | 405 | 3.646.210 | 0 | 8 | 3.756.583 | 3.787.944 | 1,0083 |
| self | 4 | 530 | 4.557.769 | 4.307 | 3 | 4.726.209 | 4.758.792 | 1,0069 |
| 16 espaços | 16 | 530 | 4.557.769 | 10.754 | 15 | 5.251.112 | 6.859.755 | 1,3063 |
| NotImplementedError | 19 | 530 | 4.557.769 | 26 | 18 | 4.565.335 | 4.560.897 | 0,9990 |
| return ¤ (ausente) | 8 | 530 | 4.557.769 | 0 | 8 | 4.705.045 | 4.747.924 | 1,0091 |

### Série 2 — variando o comprimento do padrão

Pré = comparações no pré-processamento (no ingênuo é sempre 0).

| Padrão / família | m | Arquivos | N | Ocorrências | Pré KMP | Busca KMP | Busca ingênuo | Ingênuo ÷ KMP (totais) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| indentação | 1 | 530 | 4.557.769 | 704.097 | 0 | 4.557.769 | 4.557.769 | 1,0000 |
| indentação | 2 | 530 | 4.557.769 | 341.630 | 1 | 4.920.236 | 5.261.348 | 1,0693 |
| indentação | 4 | 530 | 4.557.769 | 228.402 | 3 | 5.033.464 | 5.885.508 | 1,1693 |
| indentação | 8 | 530 | 4.557.769 | 87.894 | 7 | 5.173.972 | 6.549.026 | 1,2658 |
| indentação | 16 | 530 | 4.557.769 | 10.754 | 15 | 5.251.112 | 6.859.755 | 1,3063 |
| indentação | 32 | 530 | 4.557.769 | 1.031 | 31 | 5.260.835 | 6.907.866 | 1,3131 |
| indentação | 64 | 530 | 4.557.769 | 259 | 63 | 5.261.607 | 6.901.562 | 1,3117 |
| frase de licença | 1 | 530 | 4.557.769 | 13.473 | 0 | 4.557.769 | 4.557.769 | 1,0000 |
| frase de licença | 2 | 530 | 4.557.769 | 166 | 1 | 4.571.076 | 4.570.724 | 0,9999 |
| frase de licença | 4 | 530 | 4.557.769 | 10 | 3 | 4.571.232 | 4.569.867 | 0,9997 |
| frase de licença | 8 | 530 | 4.557.769 | 4 | 7 | 4.571.238 | 4.567.812 | 0,9992 |
| frase de licença | 16 | 530 | 4.557.769 | 4 | 16 | 4.571.234 | 4.563.697 | 0,9983 |
| frase de licença | 32 | 530 | 4.557.769 | 4 | 33 | 4.571.230 | 4.555.619 | 0,9966 |
| frase de licença | 64 | 530 | 4.557.769 | 4 | 67 | 4.571.222 | 4.539.983 | 0,9932 |
| ausente | 1 | 530 | 4.557.769 | 0 | 0 | 4.557.769 | 4.557.769 | 1,0000 |
| ausente | 2 | 530 | 4.557.769 | 0 | 1 | 5.261.866 | 5.261.348 | 0,9999 |
| ausente | 4 | 530 | 4.557.769 | 0 | 5 | 5.261.866 | 5.885.508 | 1,1185 |
| ausente | 8 | 530 | 4.557.769 | 0 | 13 | 5.261.866 | 6.549.026 | 1,2446 |
| ausente | 16 | 530 | 4.557.769 | 0 | 22 | 5.248.104 | 6.638.677 | 1,2650 |
| ausente | 32 | 530 | 4.557.769 | 0 | 42 | 5.248.088 | 6.627.953 | 1,2629 |
| ausente | 64 | 530 | 4.557.769 | 0 | 79 | 5.248.088 | 6.605.854 | 1,2587 |

## Discussão

**Os dois algoritmos concordam.** Todas as configurações produziram conjuntos de ocorrências
idênticos.

**Crescimento com $N$.** Para um padrão fixo, as comparações dos dois algoritmos crescem
aproximadamente em linha reta com $N$, como previsto por $\Theta(N)$ para o KMP. A inclinação
depende do conteúdo, não só do tamanho: no degrau de 20% para 40% entra o arquivo
`ext/requests-logo.svg` (883.794 caracteres, 19% do corpus), quase sem indentação. As
ocorrências de 16 espaços passam apenas de 2.728 para 2.739 e a razão ingênuo/KMP cai de 1,38
para 1,21, o que explica a mudança de inclinação nessa curva.

**O KMP ficou sempre dentro de $[N, 2N]$.** O máximo observado foi cerca de $1{,}20N$, para
16 espaços no menor subconjunto; no corpus completo, cerca de $1{,}15N$.

**O ingênuo ficou muito longe de $mN$.** O máximo foi cerca de $1{,}65N$ (mesmo caso), e
$1{,}52N$ no corpus completo, quando o pior caso para $m = 64$ permitiria $64N$, perto de
292 milhões. Em código real a maioria dos alinhamentos falha no primeiro ou nos primeiros
caracteres. O pior caso exige casamentos parciais longos em quase todas as posições, que aqui
só aparecem em trechos de indentação, e esses são curtos.

**Onde o KMP ajuda.** Em padrões que começam com trechos muito repetidos no texto. Na família
*indentação*, o custo do ingênuo por alinhamento é limitado por $m$ e pelo tamanho da sequência
de espaços: por isso cresce até $m \approx 16$ e depois estabiliza, pois sequências mais longas
são raras (1.031 ocorrências para $m = 32$). A vantagem máxima na série 2 foi de 31%, e a maior
de todas, 38%, no menor subconjunto da série 1.

**Um resultado exato.** Na família *ausente*, para $m = 2, 4, 8$ o KMP fez 5.261.866 comparações
de busca, que é $4.557.769 + 704.097$: o tamanho do corpus mais o número de espaços nele (as
ocorrências da família *indentação* com $m = 1$). Como `¤` nunca casa, cada avanço de $j$ é
desfeito depois por um recuo, que custa uma comparação extra. O valor não depende de $m$ nesse
intervalo, enquanto o do ingênuo sobe de 5,26 para 6,55 milhões.

**O ingênuo venceu em vários casos.** `NotImplementedError` (todos os tamanhos), a *frase de
licença* com $m \ge 2$ e o padrão ausente com $m = 2$. Há dois motivos:

1. **Fim de arquivo.** O ingênuo só testa os $n_i - m + 1$ alinhamentos que cabem no arquivo (e
   nenhum quando $n_i < m$); o KMP, na forma clássica implementada, lê os $n_i$ caracteres. A
   diferença acumula por arquivo, até cerca de $k(m-1)$. Para a frase com $m = 64$,
   $k(m-1) = 33.390$ e a diferença medida foi 31.239. No ausente com $m = 2$, $k(m-1) = 530$ e a
   diferença foi 518.
2. **Primeiro caractere pouco frequente.** Com `T` ou `N` quase não há casamentos parciais, então
   o ingênuo já faz perto de uma comparação por alinhamento e não sobra o que o KMP economizar.

São diferenças menores que 1% (razão mínima de 0,993), compatíveis com a análise assintótica,
que garante limites de pior caso e não uma vitória em toda entrada. Um corte antecipado no KMP
quando o restante do arquivo não comporta o padrão reduziria o primeiro efeito; não foi feito
para manter o algoritmo clássico.

**Pré-processamento.** Ficou entre 0 e 79 comparações, sempre dentro de $2m - 3$ e desprezível
diante dos milhões da busca. Isso depende do reaproveitamento: uma tabela por arquivo custaria,
no padrão ausente com $m = 64$, $530 \times 79 = 41.870$ comparações.

**Limitações.** Os três projetos são em Python e têm escala parecida, e os padrões foram
escolhidos à mão. Os números valem para este corpus. Comparações de caracteres também não
equivalem a tempo de execução.
