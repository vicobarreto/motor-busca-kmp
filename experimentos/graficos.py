"""Gráficos de linha em SVG, só com a biblioteca padrão."""

import math
from pathlib import Path
from xml.sax.saxutils import escape

LARGURA_PAINEL, ALTURA_PAINEL = 430, 300
_ESQ, _DIR, _TOPO, _BASE = 66, 20, 38, 48
_TINTA, _TINTA_SUAVE, _GRADE = "#1f2328", "#59636e", "#e3e6ea"

# nome na legenda, cor, tracejado, marcador (a identidade não depende só da cor)
_ESTILOS = {
    "kmp": ("KMP", "#2a78d6", "", "circulo"),
    "naive": ("Ingênuo", "#eb6834", "7 5", "quadrado"),
}


def _texto(x, y, conteudo, tamanho=12, cor=_TINTA_SUAVE, ancora="middle", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{tamanho}" fill="{cor}" '
            f'text-anchor="{ancora}" {extra}>{escape(conteudo)}</text>')


def _marcador(forma, x, y, cor):
    if forma == "circulo":
        return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{cor}" '
                'stroke="#fff" stroke-width="1.5"/>')
    return (f'<rect x="{x - 4:.1f}" y="{y - 4:.1f}" width="8" height="8" fill="{cor}" '
            'stroke="#fff" stroke-width="1.5"/>')


def _passo(maximo):
    """Passo "redondo" que divide o eixo em cerca de cinco intervalos."""
    bruto = maximo / 5
    base = 10 ** math.floor(math.log10(bruto))
    return next(base * f for f in (1, 2, 2.5, 5, 10) if base * f >= bruto)


def _painel(origem_x, origem_y, maximo_y, titulo, rotulo_x, marcas_x, series, log_x):
    """``series`` é {algoritmo: [(x, y)]}; y em milhões de comparações, a partir de zero."""
    x0, x1 = origem_x + _ESQ, origem_x + LARGURA_PAINEL - _DIR
    y0, y1 = origem_y + ALTURA_PAINEL - _BASE, origem_y + _TOPO
    transformar = math.log2 if log_x else float
    xs = [transformar(x) for pontos in series.values() for x, _ in pontos]
    minimo_x = min(xs) if log_x else 0.0
    maximo_x = max(xs)
    passo = _passo(maximo_y)
    topo_y = passo * math.ceil(maximo_y / passo)

    def px(x):
        return x0 + (transformar(x) - minimo_x) / (maximo_x - minimo_x) * (x1 - x0)

    def py(y):
        return y0 - y / topo_y * (y0 - y1)

    svg = [_texto((x0 + x1) / 2, origem_y + 22, titulo, 14, _TINTA, extra='font-weight="600"')]
    for i in range(round(topo_y / passo) + 1):
        y = i * passo
        svg.append(f'<line x1="{x0}" x2="{x1}" y1="{py(y):.1f}" y2="{py(y):.1f}" stroke="{_GRADE}"/>')
        svg.append(_texto(x0 - 8, py(y) + 4, f"{y:g}".replace(".", ","), 11, ancora="end"))
    for valor, rotulo in marcas_x:
        svg.append(_texto(px(valor), y0 + 17, rotulo, 11))
    svg.append(_texto((x0 + x1) / 2, y0 + 36, rotulo_x))
    svg.append(_texto(0, 0, "comparações (milhões)", ancora="middle",
                      extra=f'transform="translate({origem_x + 16},{(y0 + y1) / 2}) rotate(-90)"'))
    for algoritmo, (_, cor, tracejado, forma) in _ESTILOS.items():
        pontos = series[algoritmo]
        caminho = " ".join(f"{px(x):.1f},{py(y):.1f}" for x, y in pontos)
        svg.append(f'<polyline points="{caminho}" fill="none" stroke="{cor}" '
                   f'stroke-width="2" stroke-dasharray="{tracejado}"/>')
        svg += [_marcador(forma, px(x), py(y), cor) for x, y in pontos]
    return svg


def _figura(destino: Path, titulo, paineis, colunas):
    largura = LARGURA_PAINEL * colunas
    altura = 66 + ALTURA_PAINEL * math.ceil(len(paineis) / colunas)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" '
           f'viewBox="0 0 {largura} {altura}" font-family="Segoe UI, Helvetica, Arial, sans-serif">',
           f'<rect width="{largura}" height="{altura}" fill="#fff"/>',
           _texto(largura / 2, 26, titulo, 16, _TINTA, extra='font-weight="600"')]
    for posicao, (nome, cor, tracejado, forma) in enumerate(_ESTILOS.values()):
        x = largura / 2 - 110 + posicao * 130
        svg.append(f'<line x1="{x}" x2="{x + 34}" y1="48" y2="48" stroke="{cor}" '
                   f'stroke-width="2" stroke-dasharray="{tracejado}"/>')
        svg.append(_marcador(forma, x + 17, 48, cor))
        svg.append(_texto(x + 42, 52, nome, 13, _TINTA, "start"))
    # Mesma escala vertical em todos os painéis, para que sejam comparáveis.
    maximo_y = max(y for p in paineis for pontos in p[3].values() for _, y in pontos)
    for indice, painel in enumerate(paineis):
        origem_x = LARGURA_PAINEL * (indice % colunas)
        origem_y = 66 + ALTURA_PAINEL * (indice // colunas)
        svg += _painel(origem_x, origem_y, maximo_y, *painel)
    svg.append("</svg>")
    destino.write_text("\n".join(svg) + "\n", encoding="utf-8", newline="\n")


def _series(linhas, eixo_x, escala_x=1):
    series = {algoritmo: [] for algoritmo in _ESTILOS}
    for linha in linhas:
        series[linha["algoritmo"]].append((linha[eixo_x] / escala_x, linha["comp_total"] / 1e6))
    return series


def gerar_graficos(linhas, pasta: Path):
    por_n = [linha for linha in linhas if linha["serie"] == "N"]
    paineis = []
    for familia in dict.fromkeys(linha["familia"] for linha in por_n):
        series = _series([l for l in por_n if l["familia"] == familia], "N", 1e6)
        marcas = [(v, str(v)) for v in range(0, int(max(x for x, _ in series["kmp"])) + 1)]
        paineis.append((familia, "N (milhões de caracteres)", marcas, series, False))
    _figura(pasta / "comparacoes_por_N.svg",
            "Comparações totais em função do tamanho do corpus (N)", paineis, 2)

    por_m = [linha for linha in linhas if linha["serie"] == "m"]
    paineis = []
    for familia in dict.fromkeys(linha["familia"] for linha in por_m):
        series = _series([l for l in por_m if l["familia"] == familia], "m")
        marcas = [(x, str(int(x))) for x, _ in series["kmp"]]
        paineis.append((familia, "m (caracteres, escala log₂)", marcas, series, True))
    _figura(pasta / "comparacoes_por_m.svg",
            "Comparações totais em função do comprimento do padrão (m)", paineis, 3)
