"""
cripta.py - Opción 1: La cripta del nigromante (duelo Paladín vs Nigromante).

Solo reglas del juego: sin minimax y sin impresión por consola.

Decisiones de diseño (acordadas con el equipo):
  * Las curas (Poción y Drenar vida) nunca superan los PV iniciales (12 y 11).
  * Drenar vida cura el daño REAL causado (después de que el escudo lo reduzca).
  * El escudo solo se gasta si el daño es mayor que 0 antes de reducirlo
    (una Maldición que falla no gasta el escudo).
  * Orden de desempate: Escudo primero en ambos y luego el resto en el orden de la tabla.
"""
from typing import List, NamedTuple, Tuple

from juego_base import Juego
from reglas import MAX_TURNOS, PERSONA, PNJ, Accion, Resultado, por_dado, sin_dado

PV_PALADIN = 12
PV_NIGROMANTE = 11
REDUCCION_ESCUDO = 3
DANO_MALDICION = 6
BONO_POCION = 2          # Poción: d4 + 2

ESCUDO, ESPADA, GOLPE, POCION = "Escudo", "Espada", "Golpe sagrado", "Poción"
RAYO, MALDICION, DRENAR = "Rayo", "Maldición", "Drenar vida"

# Orden de desempate (Escudo primero, luego el orden de la tabla del enunciado)
ORDEN_PALADIN = [ESCUDO, ESPADA, GOLPE, POCION]
ORDEN_NIGROMANTE = [ESCUDO, RAYO, MALDICION, DRENAR]

NOMBRE = {PERSONA: "El paladín", PNJ: "El nigromante"}
PV_MAX = {PERSONA: PV_PALADIN, PNJ: PV_NIGROMANTE}


# Estado completo de la partida en un momento determinado.
# Incluye turno, PV, escudos y recursos especiales disponibles.
class EstadoCripta(NamedTuple):
    turno: int               # turnos ya jugados (0..6)
    pv_paladin: int
    pv_nigromante: int
    escudo_paladin: bool
    escudo_nigromante: bool
    pocion: bool             # el paladín aún tiene la poción
    drenar: bool             # el nigromante aún tiene Drenar vida


# ---------- ayudas internas -------------------------------------------------


# Cambia la perspectiva según el jugador que tenga el turno.
# Así una acción se puede procesar igual para el paladín y el nigromante.
def _vista(e: EstadoCripta, quien: str) -> Tuple[int, bool, int, bool]:
    """(pv_yo, escudo_yo, pv_rival, escudo_rival) desde el punto de vista de 'quien'."""
    if quien == PERSONA:
        return e.pv_paladin, e.escudo_paladin, e.pv_nigromante, e.escudo_nigromante
    return e.pv_nigromante, e.escudo_nigromante, e.pv_paladin, e.escudo_paladin



# vuelve a ubicar los valores en el paladín o el nigromante según quién jugó. Siempre suma 1 al turno.
# "extra" sirve para marcar que ya se gastó la poción o Drenar vida
def _armar(e: EstadoCripta, quien: str, pv_yo, esc_yo, pv_rival, esc_rival, **extra) -> EstadoCripta:
    """Estado siguiente: avanza el turno y deja los valores de cada bando."""
    if quien == PERSONA:
        return e._replace(turno=e.turno + 1, pv_paladin=pv_yo, escudo_paladin=esc_yo,
                          pv_nigromante=pv_rival, escudo_nigromante=esc_rival, **extra)
    return e._replace(turno=e.turno + 1, pv_nigromante=pv_yo, escudo_nigromante=esc_yo,
                      pv_paladin=pv_rival, escudo_paladin=esc_rival, **extra)



# Si el objetivo tiene escudo, este reduce el daño como máximo 3 puntos.
# El escudo se consume solo cuando el daño (> 0), por eso una Maldición fallida no lo desperdicia.
def _recibir_dano(pv: int, escudo: bool, dano: int) -> Tuple[int, bool, int]:
    """Aplica daño con la regla del escudo. Devuelve (pv_nuevo, escudo_nuevo, daño_real)."""
    if dano > 0 and escudo:
        dano = max(0, dano - REDUCCION_ESCUDO)
        escudo = False
    return max(0, pv - dano), escudo, dano


# Solo arma el mensaje que ve el jugador; no afecta las reglas.
def _texto_dano(objetivo: str, bruto: int, real: int) -> str:
    if bruto == 0:
        return "el ataque falla, no pasa nada"
    if real < bruto:
        return f"{objetivo.lower()} recibe {real} de daño (el escudo absorbió {bruto - real})"
    return f"{objetivo.lower()} recibe {real} de daño"


# ---------- el juego --------------------------------------------------------

class Cripta(Juego):
    id = "cripta"
    nombre = "La cripta del nigromante"
    nombre_persona = "Paladín"
    nombre_pnj = "Nigromante"

    def estado_inicial(self) -> EstadoCripta:
        # Turno 0, PV completos, sin escudos, y ambos con su habilidad única disponible.
        return EstadoCripta(0, PV_PALADIN, PV_NIGROMANTE, False, False, True, True)

    def acciones_legales(self, e: EstadoCripta) -> List[Accion]:

        # Aquí se aplican las restricciones: no se puede activar un escudo que ya
        # está puesto, y la Poción y Drenar vida solo se usan una vez en la partida.
        # Recorrer "orden" mantiene las acciones siempre en el mismo orden (desempate).
        quien = self.quien_juega(e)
        _, escudo_yo, _, _ = _vista(e, quien)
        orden = ORDEN_PALADIN if quien == PERSONA else ORDEN_NIGROMANTE
        legales = []
        for nombre in orden:
            if nombre == ESCUDO and escudo_yo:        # no se puede si ya está activo
                continue
            if nombre == POCION and not e.pocion:     # una sola vez
                continue
            if nombre == DRENAR and not e.drenar:     # una sola vez
                continue
            legales.append(Accion(nombre))
        return legales


    # Calcula todas las ramas posibles de una acción con sus probabilidades.
    # Las acciones con dado pueden producir resultados distintos según la cara.     
    def resultados_crudos(self, e: EstadoCripta, accion: Accion) -> List[Resultado]:
        quien = self.quien_juega(e)
        rival = PNJ if quien == PERSONA else PERSONA
        pv_yo, esc_yo, pv_rv, esc_rv = _vista(e, quien)
        yo, otro = NOMBRE[quien], NOMBRE[rival]
        n = accion.nombre

        # El escudo activa una protección que reduce el siguiente daño recibido.
        if n == ESCUDO:
            nuevo = _armar(e, quien, pv_yo, True, pv_rv, esc_rv)
            return sin_dado(nuevo, f"{yo.lower()} activa su escudo")

        # Espada y Rayo son la misma mecánica: d4, siempre aciertan, y el daño
        # es el valor del dado (pasa antes por el escudo del rival).
        if n in (ESPADA, RAYO):                       # daño d4, siempre acierta
            def f(cara):
                pv, esc, real = _recibir_dano(pv_rv, esc_rv, cara)
                return _armar(e, quien, pv_yo, esc_yo, pv, esc), _texto_dano(otro, cara, real)
            return por_dado("d4", f)


        # Golpe sagrado y Maldición también son iguales: d6, con 4, 5 o 6 (50%)
        # hacen 6 de daño; con 1, 2 o 3 fallan y no pasa nada.
        if n in (GOLPE, MALDICION):                   # d6: 4 o más hace 6 de daño
            def f(cara):
                bruto = DANO_MALDICION if cara >= 4 else 0
                pv, esc, real = _recibir_dano(pv_rv, esc_rv, bruto)
                return _armar(e, quien, pv_yo, esc_yo, pv, esc), _texto_dano(otro, bruto, real)
            return por_dado("d6", f)

        # La poción cura d4 + 2 pero con tope en los PV máximos, y se marca como
        # usada (pocion=False) para que no vuelva a ser una acción legal.
        if n == POCION:                               # d4 + 2, sin pasar del máximo
            def f(cara):
                cura = cara + BONO_POCION
                pv = min(PV_MAX[quien], pv_yo + cura)
                return (_armar(e, quien, pv, esc_yo, pv_rv, esc_rv, pocion=False),
                        f"{yo.lower()} recupera {pv - pv_yo} PV")
            return por_dado("d4", f)

        # Drenar vida hace daño d4 y se cura exactamente el daño REAL
        # (ya descontado el escudo). También se marca como usada.
        if n == DRENAR:                               # d4 de daño y se cura lo causado
            def f(cara):
                pv_r, esc_r, real = _recibir_dano(pv_rv, esc_rv, cara)
                pv = min(PV_MAX[quien], pv_yo + real)
                return (_armar(e, quien, pv, esc_yo, pv_r, esc_r, drenar=False),
                        f"{otro.lower()} pierde {real} PV y {yo.lower()} recupera {pv - pv_yo}")
            return por_dado("d4", f)

        raise ValueError(f"Acción desconocida: {accion}")

    def es_terminal(self, e: EstadoCripta) -> bool:
        # El duelo acaba si alguien llega a 0 PV o se cumplen los 6 turnos
        return e.pv_paladin <= 0 or e.pv_nigromante <= 0 or e.turno >= MAX_TURNOS

    
    def utilidad(self, e: EstadoCripta) -> int:
        # Elimina al enemigo vale -1 o +1 según corresponda.
# Si nadie muere, gana quien tenga mayor cantidad de PV al finalizar.
        if e.pv_paladin <= 0:
            return 1
        if e.pv_nigromante <= 0:
            return -1
        return (e.pv_nigromante > e.pv_paladin) - (e.pv_nigromante < e.pv_paladin)

    def motivo_final(self, e: EstadoCripta) -> str:
        # Texto para mostrar en consola por qué terminó la partida.
        if e.pv_paladin <= 0:
            return "el paladín llegó a 0 PV"
        if e.pv_nigromante <= 0:
            return "el nigromante llegó a 0 PV"
        return f"pasaron los 6 turnos ({e.pv_paladin} PV del paladín contra {e.pv_nigromante} del nigromante)"


    # Esta es la heurística de la estrategia voraz: no mira el futuro, solo
    # evalúa qué tan bien quedó después de la acción. Se usa ±100 para que
    # ganar o perder siempre pese más que cualquier diferencia de PV.
    def valor_voraz(self, e: EstadoCripta, quien: str) -> float:
        """Efecto inmediato = diferencia de PV (propios - rival). Matar vale muchísimo."""
        yo, _, rival, _ = _vista(e, quien)
        if rival <= 0:
            return 100
        if yo <= 0:
            return -100
        return yo - rival
    