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

#calcula los pasos mínimos entre cada par de salas usando búsqueda en anchura (BFS)
#se usa para saber si el pícaro está exactamente a 2 pasos (para la acción Correr)
def _distancias():
    """Pasos mínimos entre cada par de salas (búsqueda en anchura)."""
    dist = {}                                   #diccionario vacio donde se guardarán las distancias
    for origen in SALAS:                        #recorre cada sala como punto de partida (1, 2, 3, 4, 5)
        dist[origen] = {origen: 0}               #la distancia de una sala a sí misma es 0
        cola = deque([origen])                  #Una cola FIFO que empieza con la sala de origen
        while cola:
            s = cola.popleft()                  #saca la primera sala de la cola, es decir, la más antigua
            for v in VECINOS[s]:                #todas las salas vecinas de s
                if v not in dist[origen]:       #si aún no se ha visitado ese vecino
                    dist[origen][v] = dist[origen][s] + 1   #su distancia es la distancia de s + 1 paso
                    cola.append(v)              #se agrega a la cola para explorar sus vecinos
    return dist             #return diccionario con todas las distancias

#se guardan las distancias en una variable global para no volver a recalcularlas
DIST = _distancias()


class EstadoDragon(NamedTuple):
    turno: int                   # turnos ya jugados (0..6)
    sala_picaro: int             #sala donde está el picaro
    sala_guardian: int           #sala donde está el guardián
    ruido: int                   #nivel de ruido (0..3)
    escondido: bool              # el pícaro está escondido
    recogidos: FrozenSet[int]    # salas cuyo tesoro ya se recogió
    capturado: bool              #True si el guardián capturó al picaro


def puntos_tesoro(e: EstadoDragon) -> int:
    #suma los puntos de tesoro de las salas ya recogidas
    return sum(TESOROS[s] for s in e.recogidos)      


def _recoger(recogidos: FrozenSet[int], sala: int) -> FrozenSet[int]:
    """Al llegar a una sala con tesoro se recoge solo (una vez por tesoro)."""
    if sala in TESOROS and sala not in recogidos:   #la sala tiene tesoro y no se ha recogido?
        return recogidos | {sala}               # Une el conjunto actual con la nueva sala.
    return recogidos

#clase principal que implementa la interfaz de juego para el dragón
class Dragon(Juego):
    id = "dragon"
    nombre = "La guarida del dragón"
    nombre_persona = "Pícaro"
    nombre_pnj = "Guardián"

    def estado_inicial(self) -> EstadoDragon:
        #turno 0, picaro en la sala 1, guardian en la sala 3, ruido 0, escondido false, sin tesoros, capturado false
        return EstadoDragon(0, SALA_PICARO, SALA_GUARDIAN, 0, False, frozenset(), False)

    #devuelve las acciones que puede hacer el jugador del turno
    def acciones_legales(self, e: EstadoDragon) -> List[Accion]:
        #si el que juega es la persona (picaro)
        if self.quien_juega(e) == PERSONA:
            acciones = [Accion(CAMINAR, s) for s in VECINOS[e.sala_picaro]]                 #caminar a cada vecino
            #recorre todas las salas y solo agrega las que están a 2 pasos de distancia
            acciones += [Accion(CORRER, s) for s in SALAS if DIST[e.sala_picaro][s] == 2]   #correr a salas a 2 pasos
            acciones.append(Accion(ESCONDERSE))                                             #esconderse
            return acciones
        #acciones guardián
        acciones = [Accion(PATRULLAR, s) for s in VECINOS[e.sala_guardian]]     #guardián: Patrullar a cada vecino
        if e.sala_guardian == e.sala_picaro:                #guardian y picaro están en la misma sala
            acciones.append(Accion(ATRAPAR))                #atrapar
        if e.sala_picaro in VECINOS[e.sala_guardian]:       #picaro está en una sala vecina a la que está guardián
            acciones.append(Accion(LANZAR_RED))             #lanzar red
        acciones.append(Accion(ESPERAR))                    #esperar
        return acciones

    #genera las ramas del dado para cada acción. Usa por_dado o sin_dado según sea el caso
    def resultados_crudos(self, e: EstadoDragon, accion: Accion) -> List[Resultado]:
        n, destino = accion.nombre, accion.destino      #extrae el nombre y el destino
        #el estado base al que se llega (antes de aplicar los efectos del dado)
        siguiente = e._replace(turno=e.turno + 1)

        # ----- acciones del pícaro -----
        if n == CAMINAR:
            #el pícaro se mueve a la sala 'destino' y deja de estar escondido
            base = siguiente._replace(sala_picaro=destino, escondido=False,
                                      recogidos=_recoger(e.recogidos, destino))

            #función f para el dado
            def f(cara):
                #Si saca 1 o 2, sube el ruido
                if cara <= RUIDO_CAMINAR:
                    return base._replace(ruido=e.ruido + 1), "camina haciendo ruido"
                # si saca 3, 4, 5 o 6, no sube el ruido
                return base, "camina sin hacer ruido"
            return por_dado("d6", f) # Lanza el d6 y aplica la función f

        if n == CORRER:
            #al correr no hay dado, siempre sube el ruido +1 y se mueve a destino
            nuevo = siguiente._replace(sala_picaro=destino, escondido=False, ruido=e.ruido + 1,
                                       recogidos=_recoger(e.recogidos, destino))
            return sin_dado(nuevo, "corre y el ruido sube 1")

        if n == ESCONDERSE:
            # Se queda en la misma sala y se marca como escondido
            return sin_dado(siguiente._replace(escondido=True), "se esconde")

        # ----- acciones del guardián -----
        if n == PATRULLAR:
            # Se mueve a la sala destino sin usar dados
            return sin_dado(siguiente._replace(sala_guardian=destino), "patrulla")

        if n in (ATRAPAR, LANZAR_RED):
            #el umbral de éxito depende de la acción y de si está escondido
            if n == ATRAPAR:
                umbral = ATRAPAR_ESCONDIDO if e.escondido else ATRAPAR_VISIBLE
            else:
                umbral = RED_ESCONDIDO if e.escondido else RED_VISIBLE

            def f(cara):
                #si se saca el umbral o más, captura al picaro
                if cara >= umbral:
                    return siguiente._replace(capturado=True), "¡captura al pícaro!"
                #si no, falla
                return siguiente, "falla"
            return por_dado("d6", f)        #lanza el d6 y aplica la función f

        if n == ESPERAR:
            return sin_dado(siguiente, "espera")

        raise ValueError(f"Acción desconocida: {accion}") #error, la acción no existe

    def es_terminal(self, e: EstadoDragon) -> bool:
        #true si la partida terminó (hubo captura, se llegó al ruido maximo o se jugaron los 6 turnos)
        return e.capturado or e.ruido >= RUIDO_MAX or e.turno >= MAX_TURNOS

    def utilidad(self, e: EstadoDragon) -> int:
        """Sin empates: +1 gana el guardián, -1 gana el pícaro."""
        #si capturaron o el ruido llegó al máximo, gana el guardián
        if e.capturado or e.ruido >= RUIDO_MAX:
            return 1
        #si pasaron los turnos, el picaro gana si tiene 3 o más de tesoro
        return -1 if puntos_tesoro(e) >= META_TESORO else 1

    #texto que explica por qué terminó la partida
    def motivo_final(self, e: EstadoDragon) -> str:
        if e.capturado:
            return "el guardián capturó al pícaro"
        if e.ruido >= RUIDO_MAX:
            return "el ruido llegó a 3 y el dragón despertó"
        return f"pasaron los 6 turnos con {puntos_tesoro(e)} puntos de tesoro (se necesitan {META_TESORO})"

    #solo lo usa el jugador voraz, mide el beneficio de inmediato
    def valor_voraz(self, e: EstadoDragon, quien: str) -> float:
        """Efecto inmediato.
        Pícaro: tesoro robado menos ruido; perder de inmediato vale -100.
        Guardián: capturar vale +100; si no, estar más cerca del pícaro es mejor."""
        pierde_picaro = e.capturado or e.ruido >= RUIDO_MAX
        if quien == PERSONA:
            return -100 if pierde_picaro else puntos_tesoro(e) - e.ruido
        return 100 if pierde_picaro else -DIST[e.sala_guardian][e.sala_picaro]
