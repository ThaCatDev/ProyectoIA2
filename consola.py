"""
consola.py - Toda la interfaz de texto (lo único que imprime y lee del teclado).

  * render_estado / resumen_estado: cómo se ve cada escenario.
  * JugadorHumano: pide la acción por teclado.
  * ObservadorConsola: muestra estado, acción, dado y, en los turnos del PNJ,
    el valor de cada acción, la elegida, los nodos recorridos y el tiempo.
  * arbol_texto: dibuja en texto el árbol (MAX/MIN/AZAR) desde un estado, para
    comparar con el cálculo a mano del informe.
"""
from fractions import Fraction

import cripta as cr
import dragon as dr
from jugadores import Decision, Jugador
from partida import Observador
from reglas import MAX_TURNOS, PERSONA, PNJ


class SalirDelJuego(Exception):
    pass


# ---------- cómo se ve cada escenario ---------------------------------------

def _si(b):
    return "sí" if b else "no"


def render_cripta(e):
    esc = lambda b: "ESCUDO ACTIVO" if b else "sin escudo"
    return (f"  Paladín    (tú)  : {e.pv_paladin:>2}/{cr.PV_PALADIN} PV | {esc(e.escudo_paladin):<13} | poción: {'disponible' if e.pocion else 'usada'}\n"
            f"  Nigromante (PNJ) : {e.pv_nigromante:>2}/{cr.PV_NIGROMANTE} PV | {esc(e.escudo_nigromante):<13} | drenar vida: {'disponible' if e.drenar else 'usado'}")


def resumen_cripta(e):
    return (f"[t{e.turno}] Paladín {e.pv_paladin}PV{'(E)' if e.escudo_paladin else ''}, "
            f"Nigromante {e.pv_nigromante}PV{'(E)' if e.escudo_nigromante else ''}, "
            f"poción={_si(e.pocion)}, drenar={_si(e.drenar)}")


def render_dragon(e):
    lineas = []
    for s in dr.SALAS:
        marcas = []
        if s == e.sala_picaro:
            marcas.append("PÍCARO" + (" (escondido)" if e.escondido else ""))
        if s == e.sala_guardian:
            marcas.append("GUARDIÁN")
        t = dr.TESOROS.get(s)
        tesoro = "sin tesoro" if t is None else ("tesoro recogido" if s in e.recogidos else f"tesoro: {t}")
        vecinas = ", ".join(str(v) for v in dr.VECINOS[s])
        lineas.append(f"  Sala {s} | {tesoro:<15} | vecinas: {vecinas:<7} | {' + '.join(marcas)}")
    lineas.append(f"  Ruido: {e.ruido}/{dr.RUIDO_MAX} | Tesoro robado: {dr.puntos_tesoro(e)} puntos (necesitas {dr.META_TESORO})")
    return "\n".join(lineas)


def resumen_dragon(e):
    return (f"[t{e.turno}] pícaro sala {e.sala_picaro}{'(oculto)' if e.escondido else ''}, guardián sala {e.sala_guardian}, "
            f"ruido {e.ruido}, tesoro {dr.puntos_tesoro(e)} {sorted(e.recogidos)}{', CAPTURADO' if e.capturado else ''}")


RENDER = {"cripta": render_cripta, "dragon": render_dragon}
RESUMEN = {"cripta": resumen_cripta, "dragon": resumen_dragon}

REGLAS_TEXTO = {
    "cripta": ("Duelo a 6 turnos (3 tuyos y 3 del PNJ, empiezas tú). Paladín 12 PV, Nigromante 11 PV.\n"
               "Gana quien deje al rival en 0 PV o, al terminar los 6 turnos, quien tenga más PV."),
    "dragon": ("Robas tesoros mientras el dragón duerme. Empiezas en la sala 1 y el guardián en la 3.\n"
               "Ganas si, tras 6 turnos, tienes 3 o más puntos de tesoro sin ser atrapado ni llegar a ruido 3."),
}

AYUDA_ACCIONES = {
    cr.ESCUDO: "el siguiente daño se reduce en 3 (no se puede si ya está activo)",
    cr.ESPADA: "daño d4, siempre acierta",
    cr.GOLPE: "d6: 4 o más hace 6 de daño",
    cr.POCION: "recuperas d4 + 2 PV (una sola vez)",
    cr.RAYO: "daño d4, siempre acierta",
    cr.MALDICION: "d6: 4 o más hace 6 de daño",
    cr.DRENAR: "daño d4 y te curas lo que causes (una sola vez)",
    dr.CAMINAR: "vas a una sala vecina; d6 de 1 o 2 sube el ruido",
    dr.CORRER: "vas a una sala a 2 pasos; el ruido sube 1 seguro",
    dr.ESCONDERSE: "no te mueves; el guardián acierta menos",
    dr.PATRULLAR: "va a una sala vecina",
    dr.ATRAPAR: "misma sala: d6 3+ (5+ si está escondido)",
    dr.LANZAR_RED: "sala vecina: d6 4+ (solo 6 si está escondido)",
    dr.ESPERAR: "no hace nada",
}


def _num(v: Fraction) -> str:
    return f"{str(v):>6}  ({float(v):+.3f})"


# ---------- jugador humano --------------------------------------------------

class JugadorHumano(Jugador):
    nombre = "Humano"

    def elegir(self, estado) -> Decision:
        acciones = self.juego.acciones_legales(estado)
        print("\nTus acciones:")
        for i, a in enumerate(acciones, 1):
            print(f"  {i}) {str(a):<20} {AYUDA_ACCIONES.get(a.nombre, '')}")
        while True:
            texto = input("Elige el número de tu acción (q para salir): ").strip().lower()
            if texto == "q":
                raise SalirDelJuego()
            if texto.isdigit() and 1 <= int(texto) <= len(acciones):
                return Decision(acciones[int(texto) - 1])
            print("  Opción no válida.")


# ---------- observador que muestra la partida --------------------------------

class ObservadorConsola(Observador):
    def __init__(self, juego, semilla=None):
        self.juego = juego
        self.semilla = semilla

    def _nombre(self, quien):
        return self.juego.nombre_persona if quien == PERSONA else self.juego.nombre_pnj

    def antes_de_elegir(self, numero, estado):
        quien = self.juego.quien_juega(estado)
        print("\n" + "=" * 70)
        print(f"TURNO {numero}/{MAX_TURNOS} - juega {self._nombre(quien)} ({'persona' if quien == PERSONA else 'PNJ'})")
        print(RENDER[self.juego.id](estado))

    def despues_de_turno(self, turno):
        d = turno.decision
        if turno.quien == PNJ and d.valores is not None:
            print("\n  Análisis del PNJ (valor = +1 gana el PNJ, -1 gana la persona):")
            for accion, valor in d.valores:
                marca = "*" if accion == d.accion else " "
                print(f"   {marca} {str(accion):<20} -> {_num(valor)}")
            if d.estadisticas is not None:
                s = d.estadisticas
                print(f"  Nodos recorridos: {s.total} (MAX {s.nodos_max}, MIN {s.nodos_min}, azar {s.nodos_azar}, "
                      f"hojas {s.hojas}, reutilizados de memoria {s.aciertos_memo}) | tiempo: {d.segundos:.4f} s")
        print(f"\n  {self._nombre(turno.quien)} elige: {d.accion}")
        r = turno.resultado
        if r.dado:
            print(f"  Dado {r.dado}: salió {r.cara}")
        print(f"  Resultado: {r.texto}")

    def al_terminar(self, resultado):
        print("\n" + "=" * 70)
        print("ESTADO FINAL")
        print(RENDER[self.juego.id](resultado.estado_final))
        print(f"FIN DE LA PARTIDA: {self.juego.motivo_final(resultado.estado_final)}.")
        print({1: "Gana el PNJ.", 0: "Empate.", -1: "¡Ganas tú!"}[resultado.utilidad])
        if self.semilla is not None:
            print(f"(semilla de los dados: {self.semilla})")


def intro(juego):
    print("\n" + "#" * 70)
    print(f"  {juego.nombre.upper()}  -  {juego.nombre_persona} (tú) contra {juego.nombre_pnj} (PNJ)")
    print("#" * 70)
    print(REGLAS_TEXTO[juego.id])


# ---------- árbol en texto (para el informe) --------------------------------

def arbol_texto(juego, estado) -> str:
    """Árbol completo desde 'estado' hasta el final. Cada nodo muestra su valor V."""
    resumen = RESUMEN[juego.id]

    def construir(e, sangria):
        pad = " " * sangria
        if juego.es_terminal(e):
            u = Fraction(juego.utilidad(e))
            return u, [f"{pad}HOJA {resumen(e)}  -> utilidad {u}"]
        es_max = juego.quien_juega(e) == PNJ
        cuerpo, valores = [], []
        for accion in juego.acciones_legales(e):
            grupos = {}
            for r in juego.resultados_crudos(e, accion):
                g = grupos.setdefault(r.estado, [Fraction(0), [], r.dado])
                g[0] += r.prob
                g[1].append(r.cara)
            sub, q = [], Fraction(0)
            for hijo, (p, caras, dado) in grupos.items():
                v_hijo, lineas_hijo = construir(hijo, sangria + 8)
                q += p * v_hijo
                etiqueta = f"p={p}" + (f"  {dado} sale {','.join(map(str, caras))}" if dado else "  sin dado")
                sub.append(f"{pad}    {etiqueta}")
                sub.extend(lineas_hijo)
            tipo_azar = "AZAR" if any(g[2] for g in grupos.values()) else "directo"
            cuerpo.append(f"{pad}  Acción {accion}  [{tipo_azar}]  Q = {q}")
            cuerpo.extend(sub)
            valores.append(q)
        v = max(valores) if es_max else min(valores)
        cabecera = f"{pad}{'MAX' if es_max else 'MIN'} {resumen(e)}   V = {v}"
        return v, [cabecera] + cuerpo

    return "\n".join(construir(estado, 0)[1])
