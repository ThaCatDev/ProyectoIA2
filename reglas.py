"""
reglas.py - Reglas comunes a todos los escenarios (sección 2 del enunciado).

Aquí está lo que comparten la Cripta y el Dragón:
  * constantes de la partida (6 turnos, quién es la PERSONA y quién el PNJ),
  * la clase Accion (nombre + destino opcional, p. ej. "Caminar -> sala 2"),
  * la clase Resultado: una rama de un nodo de AZAR con su probabilidad EXACTA,
  * funciones para construir, fusionar y sortear resultados de dados.

Este archivo no sabe nada de minimax ni de la consola.
"""
from fractions import Fraction  #para que las probabilidades sean exactas
from typing import Any, List, NamedTuple, Optional, Tuple

MAX_TURNOS = 6          # 3 de la persona + 3 del PNJ, empieza la persona
PERSONA = "PERSONA"
PNJ = "PNJ"

# Número de caras de cada dado. Cada cara tiene probabilidad exacta 1/n.
CARAS = {"d4": 4, "d6": 6}

    # Representa una acción que un jugador puede elegir.
class Accion(NamedTuple):
    """Una acción elegible. 'destino' solo se usa en el Dragón (sala a la que se va)."""
    nombre: str                             # 'nombre' es obligatorio (ej. "Espada", "Caminar").
    destino: Optional[int] = None           # 'destino' es opcional (ej. la sala a la que se mueve el pícaro).

    def __str__(self) -> str:
        if self.destino is None:
            return self.nombre
        return f"{self.nombre} -> sala {self.destino}"

# Representa UNA rama de un nodo de azar.
class Resultado(NamedTuple):
    """Una rama de azar: con probabilidad 'prob' el dado 'dado' sale 'cara'
    y el juego queda en 'estado'. Si la acción no usa dado, dado y cara son None."""
    prob: Fraction                          # 'prob' es la probabilidad EXACTA de esa rama (Fraction).
    estado: Any                             # 'estado' es el estado al que se llega.
    dado: Optional[str]
    cara: Optional[int]                     # 'dado' y 'cara' indican qué dado se lanzó y qué salió (None si no hubo dado).
    texto: str                              # 'texto' es una descripción legible para mostrar en consola.


def sin_dado(estado: Any, texto: str) -> List[Resultado]:
    """Acción determinista: una sola rama con probabilidad 1."""        #sin azar
    return [Resultado(Fraction(1), estado, None, None, texto)]

# 'f' es una función que recibe la cara y devuelve (estado, texto).
def por_dado(dado: str, f) -> List[Resultado]:
    """Construye una rama por cada cara del dado (probabilidad 1/n cada una).
    f(cara) debe devolver (estado_resultante, texto)."""    
    n = CARAS[dado]
    ramas = []
    for cara in range(1, n + 1):
        estado, texto = f(cara)
        ramas.append(Resultado(Fraction(1, n), estado, dado, cara, texto))
    return ramas

# Esto reduce el tamaño del árbol y hace el minimax más rápido.
def fusionar(resultados: List[Resultado]) -> List[Tuple[Any, Fraction]]:
    """Junta las ramas que dejan el MISMO estado sumando sus probabilidades
    (p. ej. 'sale 4, 5 o 6' pasa a ser una sola rama de probabilidad 1/2).
    Devuelve [(estado, probabilidad)] y la suma de probabilidades es 1."""
    acumulado = {}
    for r in resultados:
        acumulado[r.estado] = acumulado.get(r.estado, Fraction(0)) + r.prob
    return list(acumulado.items())

# El minimax NUNCA llama a esta función; solo la usa partida.py.
def muestrear(resultados: List[Resultado], rng) -> Resultado:
    """Lanza el dado de verdad (para jugar). Es lo ÚNICO que usa números aleatorios:
    el minimax nunca sortea, usa las probabilidades exactas de 'resultados'."""
    if resultados[0].dado is None:
        return resultados[0]
    cara = rng.randint(1, len(resultados))
    return resultados[cara - 1]          # las ramas están ordenadas por cara
