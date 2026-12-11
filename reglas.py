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
#"NamedTuple" nos da inmutabilidad, hash automático y acceso por nombre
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
    dado: Optional[str]                     #d4, d6 o None
    cara: Optional[int]                     # 'dado' y 'cara' indican qué dado se lanzó y qué salió (None si no hubo dado).
    texto: str                              # 'texto' es una descripción legible para mostrar en consola.


def sin_dado(estado: Any, texto: str) -> List[Resultado]:
    """Acción determinista: una sola rama con probabilidad 1."""        #sin azar
    #al no haber azar, el resultado siempre es el mismo, por eso la probabilidad es Fraction(1)
    #se usa Fraction(1) para asegurar que la probabilidad sea una fracción exacta y no un entero.
    #asi cuando minimax multiplique la probabilidad por el valor del estado, el resultado
    #será una fracción exacta y no un decimal
    return [Resultado(Fraction(1), estado, None, None, texto)]          #se usa fraction

# 'f' es una función que recibe la cara y devuelve (estado, texto).
def por_dado(dado: str, f) -> List[Resultado]:
    """Construye una rama por cada cara del dado (probabilidad 1/n cada una).
    f(cara) debe devolver (estado_resultante, texto)."""    
    n = CARAS[dado]                 #saber si el dado es d4 (n=4) o d6 (n=6)
    ramas = []
    for cara in range(1, n + 1):
        estado, texto = f(cara) # La función 'f' hace el cálculo real de la acción
        # Creamos una rama con probabilidad 1/n (ej 1/4 si es d4)
        ramas.append(Resultado(Fraction(1, n), estado, dado, cara, texto)) #fraciton(1,n) guarda la probabilidad exacta en fracción y no en float
    return ramas

# Esto reduce el tamaño del árbol y hace el minimax más rápido.
def fusionar(resultados: List[Resultado]) -> List[Tuple[Any, Fraction]]:
    """Junta las ramas que dejan el MISMO estado sumando sus probabilidades
    (p. ej. 'sale 4, 5 o 6' pasa a ser una sola rama de probabilidad 1/2).
    Devuelve [(estado, probabilidad)] y la suma de probabilidades es 1."""
    acumulado = {}
    for r in resultados:
        #si el resultado ya estaba en el diccionario, se suman las probabilidades
        #si es nuevo, se inicializa con su probabilidad. Inicializamos en Fraction(0) para que la suma sea exacta desde el principio.
        acumulado[r.estado] = acumulado.get(r.estado, Fraction(0)) + r.prob
    return list(acumulado.items())          #se convierte el diccionario a una lista de tuplas (estado, probabilidad)

# El minimax NUNCA llama a esta función; solo la usa partida.py.
def muestrear(resultados: List[Resultado], rng) -> Resultado:
    """Lanza el dado de verdad (para jugar). Es lo ÚNICO que usa números aleatorios:
    el minimax nunca sortea, usa las probabilidades exactas de 'resultados'."""
    #si la acción no usa dado, se devuelve directamente
    if resultados[0].dado is None:
        return resultados[0]
    # rng.randint(1, n) genera un número entero al azar entre 1 y n (ej. 1 a 6 para d6)
    cara = rng.randint(1, len(resultados))
    #se resta 1 porque las listas en Python empiezan en 0 (la cara 1 está en el índice 0).
    return resultados[cara - 1]          # las ramas están ordenadas por cara
