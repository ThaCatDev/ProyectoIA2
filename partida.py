"""
partida.py - Bucle de una partida completa (persona contra PNJ).

Pide la acción al jugador de turno, comprueba que sea legal, lanza el dado con la
semilla configurable y aplica el resultado. No imprime nada: quien quiera mostrar
la partida (la consola) se engancha con un Observador.
"""
from dataclasses import dataclass, field
from typing import List

from jugadores import Decision, Jugador
from reglas import PERSONA, Resultado, muestrear


# Cada Turno es un "registro" de lo que pasó: quién jugó, qué decidió, qué salió
# en el dado y cómo cambió el estado. Se guarda el estado de antes y de después
# para poder reconstruir y explicar la partida turno por turno.
@dataclass
class Turno:
    numero: int               # 1..6
    quien: str                # PERSONA o PNJ
    estado_antes: object
    decision: Decision
    resultado: Resultado      # rama del dado que salió
    estado_despues: object


# Resumen de toda la partida: el estado donde terminó, quién ganó y la lista
# completa de turnos. field(default_factory=list) hace que cada partida tenga su
# propia lista y no compartan una por error.
@dataclass
class ResultadoPartida:
    estado_final: object
    utilidad: int             # +1 gana el PNJ, 0 empate, -1 gana la persona
    turnos: List[Turno] = field(default_factory=list)


# Hook vacío que permite a otros componentes observar la partida.
# La consola implementa estos métodos para mostrar la información.
class Observador:
    """Ganchos vacíos; la consola los redefine para mostrar la partida."""

    def antes_de_elegir(self, numero: int, estado) -> None:
        pass

    def despues_de_turno(self, turno: Turno) -> None:
        pass

    def al_terminar(self, resultado: ResultadoPartida) -> None:
        pass


def jugar_partida(juego, persona: Jugador, pnj: Jugador, rng, observador: Observador = None) -> ResultadoPartida:
    """rng = random.Random(semilla): es lo único que decide los dados."""
    # Esta función funciona con cualquier juego (cripta o dragón) y con cualquier
    # tipo de jugador (humano, minimax, voraz o azar), porque solo usa la interfaz
    # común. Si no se pasa observador, se usa uno vacío para no preguntar "if obs"
    # en cada llamada.
    obs = observador or Observador()
    estado = juego.estado_inicial()
    turnos = []

    # Bucle principal: se repite hasta que el juego diga que llegó a un estado final.
    while not juego.es_terminal(estado):
        numero = estado.turno + 1
        quien = juego.quien_juega(estado)
        jugador = persona if quien == PERSONA else pnj

        obs.antes_de_elegir(numero, estado)
        # Solicita al jugador humano o al jugador automático que elija una acción.
        decision = jugador.elegir(estado)

        # Validación: aunque el jugador sea automático, se comprueba que la acción
        # sea legal antes de aplicarla, para detectar errores en las estrategias.
        if decision.accion not in juego.acciones_legales(estado):
            raise ValueError(f"Acción ilegal: {decision.accion}")

        # Aquí sí se "tira el dado": muestrear escoge UNA de las ramas posibles segun sus probabilidades.
        # El objeto rng contiene la semilla que hace reproducible el resultado.
        resultado = muestrear(juego.resultados_crudos(estado, decision.accion), rng)
        turno = Turno(numero, quien, estado, decision, resultado, resultado.estado)
        turnos.append(turno)
        obs.despues_de_turno(turno)
        estado = resultado.estado

    # Al salir del bucle se calcula la utilidad final (+1, 0 o -1, desde el punto
    # de vista del PNJ) y se avisa al observador que la partida terminó
    final = ResultadoPartida(estado, juego.utilidad(estado), turnos)
    obs.al_terminar(final)
    return final
