"""Algoritmos intercambiáveis, todos obedecendo ao contrato ``Algoritmo``."""

from .ingenuo import BuscaIngenua
from .kmp import BuscaKMP

ALGORITMOS = {classe.nome: classe for classe in (BuscaKMP, BuscaIngenua)}
