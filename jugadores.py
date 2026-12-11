"""
jugadores.py - Quién elige las acciones.

Todos implementan  elegir(estado) -> Decision. El jugador humano vive en consola.py
(porque necesita teclado y pantalla).

  * JugadorMinimax: calcula el valor exacto de cada acción. Si le toca al PNJ
    toma la de MAYOR valor; si le toca a la persona toma la de MENOR valor
    (así se usa como PNJ y como "persona perfecta" en el experimento 2).
  * JugadorVoraz:   mira solo el efecto inmediato de cada acción (un paso, sin
    pensar en lo que responderá el rival).
  * JugadorAzar:    escoge una acción legal al azar (uniforme).
Si hay empate entre acciones, siempre gana la primera según el orden del juego.
"""
from dataclasses import dataclass
from fractions import Fraction
from time import perf_counter
from typing import List, Optional, Tuple

from minimax import Estadisticas, Minimax, escoger
from reglas import PNJ, Accion

#decisión de un jugador
@dataclass
class Decision:
    accion: Accion
    valores: Optional[List[Tuple[Accion, Fraction]]] = None   # valor de cada acción (si el jugador los calcula)
    estadisticas: Optional[Estadisticas] = None                # nodos recorridos (solo minimax)
    segundos: float = 0.0                                       #tiempo que tardó en decidir

#clase base para todos los jugadores. Todos deben heredar de aquí e implementar "elegir"
class Jugador:
    nombre = "Jugador"

    def __init__(self, juego):
        self.juego = juego              # Guarda el juego para consultar las acciones legales

    #metodo abstracto
    def elegir(self, estado) -> Decision:
        raise NotImplementedError

#jugador que usa el algoritmo minimax para decidir
class JugadorMinimax(Jugador):
    nombre = "Minimax"

    def __init__(self, juego, minimax: Optional[Minimax] = None, memo: bool = False):
        super().__init__(juego)
        # Se puede pasar un Minimax ya creado para compartir su tabla de memoria. Si no, crea uno nuevo
        self.minimax = minimax if minimax is not None else Minimax(juego, memo=memo)

    def elegir(self, estado) -> Decision:
        #pide al minimax que calcule el valor de cada acción
        valores, estadisticas, segundos = self.minimax.evaluar(estado)
        maximizar = self.juego.quien_juega(estado) == PNJ
        return Decision(escoger(valores, maximizar), valores, estadisticas, segundos)


class JugadorVoraz(Jugador):
    nombre = "Voraz"

    def elegir(self, estado) -> Decision:
        inicio = perf_counter()                 # Empieza a medir el tiempo
        quien = self.juego.quien_juega(estado)  
        valores = []            # Aquí guardaremos el valor inmediato de cada acción
        #para cada acción legal
        for accion in self.juego.acciones_legales(estado):
            # valor esperado inmediato: suma de P(r) * valor_voraz(estado que queda)
            esperado = sum((p * self.juego.valor_voraz(hijo, quien)
                            for hijo, p in self.juego.resultados(estado, accion)), Fraction(0))
            valores.append((accion, esperado))
        #el voraz siempre maximiza
        return Decision(escoger(valores, True), valores, None, perf_counter() - inicio)


class JugadorAzar(Jugador):
    nombre = "Azar"

    def __init__(self, juego, rng):
        super().__init__(juego)
        self.rng = rng          #generador de números aleatorios (con semilla para repetir)

    def elegir(self, estado) -> Decision:
        #rng.choice() elige un elemento al azar de la lista de acciones legales
        return Decision(self.rng.choice(self.juego.acciones_legales(estado)))
