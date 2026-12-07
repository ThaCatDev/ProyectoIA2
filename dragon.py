"""
dragon.py - Opción 3: La guarida del dragón (Pícaro vs Guardián).

Solo reglas del juego: sin minimax y sin impresión por consola.

Mapa (aristas): 1-2, 1-3, 2-4, 3-4, 4-5.   Tesoros: sala 2 = 2, sala 3 = 1, sala 4 = 1, sala 5 = 1.

Decisiones de diseño (acordadas con el equipo):
  * Una acción con destino (Caminar, Correr, Patrullar) es UNA acción por cada destino
    posible; el orden de desempate es el de la tabla y luego el número de sala.
  * El pícaro puede entrar a la sala del guardián; solo lo captura Atrapar.
  * Esconderse estando escondido es legal y no cambia nada.
  * Si el ruido llega a 3 gana el guardián al instante, aunque el pícaro acabe de
    recoger un tesoro en ese mismo turno.
  * El guardián ve la posición exacta del pícaro; "escondido" solo cambia las probabilidades.
"""
from collections import deque
from typing import FrozenSet, List, NamedTuple

from juego_base import Juego
from reglas import MAX_TURNOS, PERSONA, PNJ, Accion, Resultado, por_dado, sin_dado

# ---------- el mapa y las constantes ---------------------------------------
SALAS = (1, 2, 3, 4, 5)
VECINOS = {1: (2, 3), 2: (1, 4), 3: (1, 4), 4: (2, 3, 5), 5: (4,)}
TESOROS = {2: 2, 3: 1, 4: 1, 5: 1}
SALA_PICARO = 1
SALA_GUARDIAN = 3
META_TESORO = 3
RUIDO_MAX = 3

# Éxito de las acciones del guardián: el d6 debe ser >= umbral
ATRAPAR_VISIBLE, ATRAPAR_ESCONDIDO = 3, 5
RED_VISIBLE, RED_ESCONDIDO = 4, 6
RUIDO_CAMINAR = 2        # al caminar, el ruido sube si el d6 es <= 2

# Acciones (en el orden de las tablas del enunciado)
CAMINAR, CORRER, ESCONDERSE = "Caminar", "Correr", "Esconderse"
PATRULLAR, ATRAPAR, LANZAR_RED, ESPERAR = "Patrullar", "Atrapar", "Lanzar red", "Esperar"


def _distancias():
    """Pasos mínimos entre cada par de salas (búsqueda en anchura)."""
    dist = {}
    for origen in SALAS:
        dist[origen] = {origen: 0}
        cola = deque([origen])
        while cola:
            s = cola.popleft()
            for v in VECINOS[s]:
                if v not in dist[origen]:
                    dist[origen][v] = dist[origen][s] + 1
                    cola.append(v)
    return dist


DIST = _distancias()


class EstadoDragon(NamedTuple):
    turno: int                   # turnos ya jugados (0..6)
    sala_picaro: int
    sala_guardian: int
    ruido: int
    escondido: bool              # el pícaro está escondido
    recogidos: FrozenSet[int]    # salas cuyo tesoro ya se recogió
    capturado: bool


def puntos_tesoro(e: EstadoDragon) -> int:
    return sum(TESOROS[s] for s in e.recogidos)


def _recoger(recogidos: FrozenSet[int], sala: int) -> FrozenSet[int]:
    """Al llegar a una sala con tesoro se recoge solo (una vez por tesoro)."""
    if sala in TESOROS and sala not in recogidos:
        return recogidos | {sala}
    return recogidos


class Dragon(Juego):
    id = "dragon"
    nombre = "La guarida del dragón"
    nombre_persona = "Pícaro"
    nombre_pnj = "Guardián"

    def estado_inicial(self) -> EstadoDragon:
        return EstadoDragon(0, SALA_PICARO, SALA_GUARDIAN, 0, False, frozenset(), False)

    def acciones_legales(self, e: EstadoDragon) -> List[Accion]:
        if self.quien_juega(e) == PERSONA:
            acciones = [Accion(CAMINAR, s) for s in VECINOS[e.sala_picaro]]
            acciones += [Accion(CORRER, s) for s in SALAS if DIST[e.sala_picaro][s] == 2]
            acciones.append(Accion(ESCONDERSE))
            return acciones
        acciones = [Accion(PATRULLAR, s) for s in VECINOS[e.sala_guardian]]
        if e.sala_guardian == e.sala_picaro:
            acciones.append(Accion(ATRAPAR))
        if e.sala_picaro in VECINOS[e.sala_guardian]:
            acciones.append(Accion(LANZAR_RED))
        acciones.append(Accion(ESPERAR))
        return acciones

    def resultados_crudos(self, e: EstadoDragon, accion: Accion) -> List[Resultado]:
        n, destino = accion.nombre, accion.destino
        siguiente = e._replace(turno=e.turno + 1)

        # ----- acciones del pícaro -----
        if n == CAMINAR:
            base = siguiente._replace(sala_picaro=destino, escondido=False,
                                      recogidos=_recoger(e.recogidos, destino))

            def f(cara):
                if cara <= RUIDO_CAMINAR:
                    return base._replace(ruido=e.ruido + 1), "camina haciendo ruido"
                return base, "camina sin hacer ruido"
            return por_dado("d6", f)

        if n == CORRER:
            nuevo = siguiente._replace(sala_picaro=destino, escondido=False, ruido=e.ruido + 1,
                                       recogidos=_recoger(e.recogidos, destino))
            return sin_dado(nuevo, "corre y el ruido sube 1")

        if n == ESCONDERSE:
            return sin_dado(siguiente._replace(escondido=True), "se esconde")

        # ----- acciones del guardián -----
        if n == PATRULLAR:
            return sin_dado(siguiente._replace(sala_guardian=destino), "patrulla")

        if n in (ATRAPAR, LANZAR_RED):
            if n == ATRAPAR:
                umbral = ATRAPAR_ESCONDIDO if e.escondido else ATRAPAR_VISIBLE
            else:
                umbral = RED_ESCONDIDO if e.escondido else RED_VISIBLE

            def f(cara):
                if cara >= umbral:
                    return siguiente._replace(capturado=True), "¡captura al pícaro!"
                return siguiente, "falla"
            return por_dado("d6", f)

        if n == ESPERAR:
            return sin_dado(siguiente, "espera")

        raise ValueError(f"Acción desconocida: {accion}")

    def es_terminal(self, e: EstadoDragon) -> bool:
        return e.capturado or e.ruido >= RUIDO_MAX or e.turno >= MAX_TURNOS

    def utilidad(self, e: EstadoDragon) -> int:
        """Sin empates: +1 gana el guardián, -1 gana el pícaro."""
        if e.capturado or e.ruido >= RUIDO_MAX:
            return 1
        return -1 if puntos_tesoro(e) >= META_TESORO else 1

    def motivo_final(self, e: EstadoDragon) -> str:
        if e.capturado:
            return "el guardián capturó al pícaro"
        if e.ruido >= RUIDO_MAX:
            return "el ruido llegó a 3 y el dragón despertó"
        return f"pasaron los 6 turnos con {puntos_tesoro(e)} puntos de tesoro (se necesitan {META_TESORO})"

    def valor_voraz(self, e: EstadoDragon, quien: str) -> float:
        """Efecto inmediato.
        Pícaro: tesoro robado menos ruido; perder de inmediato vale -100.
        Guardián: capturar vale +100; si no, estar más cerca del pícaro es mejor."""
        pierde_picaro = e.capturado or e.ruido >= RUIDO_MAX
        if quien == PERSONA:
            return -100 if pierde_picaro else puntos_tesoro(e) - e.ruido
        return 100 if pierde_picaro else -DIST[e.sala_guardian][e.sala_picaro]
