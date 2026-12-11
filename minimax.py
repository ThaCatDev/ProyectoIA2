"""
minimax.py - Minimax con decisiones aleatorias (expectiminimax).

Tres tipos de nodo:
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
    #guarda cuantos nodos de cada tipo se visitaron
    nodos_max: int = 0
    nodos_min: int = 0
    nodos_azar: int = 0
    hojas: int = 0
    aciertos_memo: int = 0       # veces que se reutilizó un valor guardado (solo memo=True)

    @property
    def total(self) -> int:
    #Suma de todos los nodos visitados
        return self.nodos_max + self.nodos_min + self.nodos_azar + self.hojas


class Minimax:
    #implementación del algoritmo, se instancia con un juego y se le llama a evaluar(estado)
    def __init__(self, juego, memo: bool = False):
        self.juego = juego
        self.memo = memo            #es un bool, True si queremos usar cache
        # self.cache es el diccionario que actúa como memoria (estado -> valor).
        # Si memo=False, este diccionario nunca se usa.
        self.cache = {}
        self.estadisticas = Estadisticas()      #se inicializan las estadisticas en 0

    # V(s): valor de un nodo de estado (MAX, MIN u hoja)
    def valor(self, estado) -> Fraction:
        juego = self.juego
        #caso base, si la partida ya terminó, devuelve la utilidad -1, 0, +1
        if juego.es_terminal(estado):
            self.estadisticas.hojas += 1
            return Fraction(juego.utilidad(estado))     #devuelve -1, 0, +1 como fracción

        #si ya se calculó ese estado, se devuelve al instante. Permite ahorrar tiempo con estados repetidos
        if self.memo:
            guardado = self.cache.get(estado)               #se busca el estado en el diccionario
            if guardado is not None:                        
                self.estadisticas.aciertos_memo += 1
                return guardado

        #quien juega en este estado? Si juega el PNJ entonces Nodo max. Si juega la persona entonces Nodo min
        es_max = juego.quien_juega(estado) == PNJ   #T si es PNJ, F si es la persona
        if es_max:
            self.estadisticas.nodos_max += 1
        else:
            self.estadisticas.nodos_min += 1

        #se recorren las acciones legales y se calcula su q (valor esperado)
        mejor = None            #mejor estado encontrado hasta ahora. None al inicio
        for accion in juego.acciones_legales(estado):
            q = self.valor_azar(estado, accion)
            #si es max, se busca el mayor q, si es min, se busca el menor
            #si es la primera acción, se guarda en mejor de una vez
            if mejor is None or (q > mejor if es_max else q < mejor):
                mejor = q

        #si se usa memoria, se guarda el resultado antes de devolverlo
        if self.memo:
            self.cache[estado] = mejor      #se guarda el estado y su valor en el diccionario
        return mejor

    # Q(s, a): valor esperado de un nodo de AZAR
    def valor_azar(self, estado, accion: Accion) -> Fraction:
        self.estadisticas.nodos_azar += 1
        total = Fraction(0)                 #acumulador exacto, empieza en 0 como fracción
        # Recorremos las ramas del dado (ya fusionadas por probabilidad)
        # juego.resultados() nos da una lista de tuplas (estado_hijo, probabilidad)
        for hijo, probabilidad in self.juego.resultados(estado, accion):
            #se suma probabilidad * valor del hijo    
            total += probabilidad * self.valor(hijo)    #llamada recursiva a valor
        return total

    # Punto de entrada: calcular el valor de cada acción desde un estado
    def evaluar(self, estado) -> Tuple[List[Tuple[Accion, Fraction]], Estadisticas, float]:
        """Devuelve una lista con (accion, valor) para cada acción legal.
        También devuelve las estadísticas de nodos y el tiempo que tardó."""
        self.estadisticas = Estadisticas()          #se reinician las estadisticas para que no se acumulen entre llamadas
        inicio = perf_counter()                     #guarda el tiempo de inicio
        if self.juego.quien_juega(estado) == PNJ:
            self.estadisticas.nodos_max += 1
        else:
            self.estadisticas.nodos_min += 1
        #se calcula el Q de cada acción legal
        # (List comprehension: para cada acción 'a', guarda la tupla (a, valor_azar(a))).
        valores = [(a, self.valor_azar(estado, a)) for a in self.juego.acciones_legales(estado)]
        segundos = perf_counter() - inicio          #cuanto tiempo pasó
        return valores, self.estadisticas, segundos

# Función auxiliar: elegir la mejor acción (respetando el orden de desempate)
def escoger(valores: List[Tuple[Accion, Fraction]], maximizar: bool) -> Accion:
    """Acción con mayor (o menor) valor. En empate gana la primera del orden."""
    mejor_a, mejor_v = None, None           #aqui se guardarán la mejor accion y su valor
    for accion, v in valores:
        # Usamos '>' y '<' estrictos para que, en caso de empate, no se reemplace la acción actual.
        # (Si usáramos '>=', el empate se quedaría con la ÚLTIMA acción, no con la primera).
        if mejor_v is None or (v > mejor_v if maximizar else v < mejor_v):
            mejor_a, mejor_v = accion, v
    return mejor_a
