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


@dataclass
class Turno:
    numero: int               # 1..6
    quien: str                # PERSONA o PNJ
    estado_antes: object
    decision: Decision
    resultado: Resultado      # rama del dado que salió
    estado_despues: object


@dataclass
class ResultadoPartida:
    estado_final: object
    utilidad: int             # +1 gana el PNJ, 0 empate, -1 gana la persona
    turnos: List[Turno] = field(default_factory=list)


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
    obs = observador or Observador()
    estado = juego.estado_inicial()
    turnos = []
    while not juego.es_terminal(estado):
        numero = estado.turno + 1
        quien = juego.quien_juega(estado)
        jugador = persona if quien == PERSONA else pnj

        obs.antes_de_elegir(numero, estado)
        decision = jugador.elegir(estado)
        if decision.accion not in juego.acciones_legales(estado):
            raise ValueError(f"Acción ilegal: {decision.accion}")

        resultado = muestrear(juego.resultados_crudos(estado, decision.accion), rng)
        turno = Turno(numero, quien, estado, decision, resultado, resultado.estado)
        turnos.append(turno)
        obs.despues_de_turno(turno)
        estado = resultado.estado

    final = ResultadoPartida(estado, juego.utilidad(estado), turnos)
    obs.al_terminar(final)
    return final
