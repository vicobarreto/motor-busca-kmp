# Relatório técnico — Motor de busca em código-fonte de múltiplos repositórios

UFRPE · Departamento de Computação · Algoritmos e Estruturas de Dados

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
