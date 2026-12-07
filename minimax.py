"""
minimax.py - Minimax con decisiones aleatorias (expectiminimax).

Tres tipos de nodo, exactamente como en la sección 3 del enunciado:
  * MAX  (juega el PNJ):      V(s) = max sobre las acciones a de  Q(s, a)
  * MIN  (juega la persona):  V(s) = min sobre las acciones a de  Q(s, a)
  * AZAR (el dado):           Q(s, a) = suma sobre los resultados r de  P(r) * V(s')
  * HOJA (partida terminada): V(s) = utilidad(s)  (+1, 0, -1 desde el punto de vista del PNJ)

Características:
  * Busca SIEMPRE hasta el final de la partida: no hay corte por profundidad
    ni función de evaluación. Como la partida dura 6 turnos, el árbol es finito.
  * Probabilidades exactas con fractions.Fraction (nada de estimar con dados).
  * memo=False: minimax puro, recorre el árbol completo (cuenta todos los nodos).
    memo=True : guarda V(s) en una tabla (estados repetidos se calculan una vez).
    Ambos dan exactamente los mismos valores; memo solo es más rápido.
  * Es genérico: solo usa la interfaz de juego_base.Juego.
"""
from dataclasses import dataclass
from fractions import Fraction
from time import perf_counter
from typing import List, Tuple

from reglas import PNJ, Accion


@dataclass
class Estadisticas:
    """Nodos recorridos en una búsqueda."""
    nodos_max: int = 0
    nodos_min: int = 0
    nodos_azar: int = 0
    hojas: int = 0
    aciertos_memo: int = 0       # veces que se reutilizó un valor guardado (solo memo=True)

    @property
    def total(self) -> int:
        return self.nodos_max + self.nodos_min + self.nodos_azar + self.hojas


class Minimax:
    def __init__(self, juego, memo: bool = False):
        self.juego = juego
        self.memo = memo
        self.cache = {}
        self.estadisticas = Estadisticas()

    # V(s): valor de un nodo de estado (MAX, MIN u hoja)
    def valor(self, estado) -> Fraction:
        juego = self.juego
        if juego.es_terminal(estado):
            self.estadisticas.hojas += 1
            return Fraction(juego.utilidad(estado))

        if self.memo:
            guardado = self.cache.get(estado)
            if guardado is not None:
                self.estadisticas.aciertos_memo += 1
                return guardado

        es_max = juego.quien_juega(estado) == PNJ
        if es_max:
            self.estadisticas.nodos_max += 1
        else:
            self.estadisticas.nodos_min += 1

        mejor = None
        for accion in juego.acciones_legales(estado):
            q = self.valor_azar(estado, accion)
            if mejor is None or (q > mejor if es_max else q < mejor):
                mejor = q

        if self.memo:
            self.cache[estado] = mejor
        return mejor

    # Q(s, a): valor esperado de un nodo de AZAR
    def valor_azar(self, estado, accion: Accion) -> Fraction:
        self.estadisticas.nodos_azar += 1
        total = Fraction(0)
        for hijo, probabilidad in self.juego.resultados(estado, accion):
            total += probabilidad * self.valor(hijo)
        return total

    def evaluar(self, estado) -> Tuple[List[Tuple[Accion, Fraction]], Estadisticas, float]:
        """Valor de cada acción legal desde 'estado' (el nodo raíz).
        Devuelve ([(accion, valor)], nodos recorridos, segundos)."""
        self.estadisticas = Estadisticas()
        inicio = perf_counter()
        if self.juego.quien_juega(estado) == PNJ:
            self.estadisticas.nodos_max += 1
        else:
            self.estadisticas.nodos_min += 1
        valores = [(a, self.valor_azar(estado, a)) for a in self.juego.acciones_legales(estado)]
        segundos = perf_counter() - inicio
        return valores, self.estadisticas, segundos


def escoger(valores: List[Tuple[Accion, Fraction]], maximizar: bool) -> Accion:
    """Acción con mayor (o menor) valor. En empate gana la primera del orden."""
    mejor_a, mejor_v = None, None
    for accion, v in valores:
        if mejor_v is None or (v > mejor_v if maximizar else v < mejor_v):
            mejor_a, mejor_v = accion, v
    return mejor_a
