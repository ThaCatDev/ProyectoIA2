"""
experimentos.py - Los tres experimentos de la sección 7.3 y su salida en CSV.

  Exp. 1: valor del estado inicial y de cada primera acción de la persona.
  Exp. 2: minimax contra minimax (la persona toma la acción de menor valor),
          muchas partidas; el promedio debe acercarse al valor del estado inicial.
  Exp. 3: tres PNJ (minimax, voraz, azar) contra una persona al azar y otra voraz.
  Extra : árbol de los dos últimos turnos de una partida real (para el informe).

Los experimentos 2 y 3 usan minimax con memo (los valores son idénticos al minimax
puro, solo que más rápido). El experimento 1 mide los dos modos.
"""
import csv
import math
import os
import random
from fractions import Fraction

from consola import arbol_texto
from jugadores import JugadorAzar, JugadorMinimax, JugadorVoraz
from minimax import Minimax
from partida import jugar_partida
from reglas import PNJ

TIPOS_PNJ = ("minimax", "voraz", "azar")
TIPOS_PERSONA = ("azar", "voraz")


def escribir_csv(ruta, columnas, filas):
    os.makedirs(os.path.dirname(ruta) or ".", exist_ok=True)
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(columnas)
        w.writerows(filas)


def crear_jugador(tipo, juego, minimax, rng):
    if tipo == "minimax":
        return JugadorMinimax(juego, minimax=minimax)
    if tipo == "voraz":
        return JugadorVoraz(juego)
    if tipo == "azar":
        return JugadorAzar(juego, rng)
    raise ValueError(tipo)


def _ventaja(juego, v):
    if v > 0:
        return f"ventaja del PNJ ({juego.nombre_pnj})"
    if v < 0:
        return f"ventaja de la persona ({juego.nombre_persona})"
    return "partida equilibrada"


# ---------- Experimento 1 ----------------------------------------------------

def experimento1(juego):
    e0 = juego.estado_inicial()
    maximizar = juego.quien_juega(e0) == PNJ
    filas_resumen, filas_acciones = [], []
    for memo in (False, True):
        mm = Minimax(juego, memo=memo)
        valores, s, seg = mm.evaluar(e0)
        v0 = max(v for _, v in valores) if maximizar else min(v for _, v in valores)
        filas_resumen.append([juego.id, "con memo" if memo else "sin memo (minimax puro)", str(v0), f"{float(v0):.6f}",
                              s.total, s.nodos_max, s.nodos_min, s.nodos_azar, s.hojas, s.aciertos_memo,
                              f"{seg:.3f}", _ventaja(juego, v0)])
        print(f"  [{juego.id}] V(estado inicial) = {v0} | {'con memo' if memo else 'sin memo'}: "
              f"{s.total} nodos, {seg:.2f} s")
        if memo:
            for a, v in valores:
                filas_acciones.append([juego.id, str(a), str(v), f"{float(v):.6f}", "SI" if v == v0 else ""])
    return filas_resumen, filas_acciones


# ---------- Experimento 2 ----------------------------------------------------

def experimento2(juego, n, semilla):
    mm = Minimax(juego, memo=True)
    v0 = Fraction(0)
    valores, _, _ = mm.evaluar(juego.estado_inicial())
    v0 = min(v for _, v in valores)       # empieza la persona (nodo MIN)

    maestro = random.Random(semilla)
    cuenta = {1: 0, 0: 0, -1: 0}
    partidas = []
    for i in range(1, n + 1):
        s_dados = maestro.getrandbits(32)
        persona = JugadorMinimax(juego, minimax=mm)
        pnj = JugadorMinimax(juego, minimax=mm)
        r = jugar_partida(juego, persona, pnj, random.Random(s_dados))
        cuenta[r.utilidad] += 1
        partidas.append([juego.id, i, s_dados, r.utilidad])

    promedio = (cuenta[1] - cuenta[-1]) / n
    varianza = (cuenta[1] + cuenta[-1]) / n - promedio ** 2
    error = math.sqrt(varianza / n)
    diferencia = abs(promedio - float(v0))
    resumen = [juego.id, n, cuenta[1], cuenta[0], cuenta[-1], f"{promedio:.4f}", str(v0), f"{float(v0):.4f}",
               f"{error:.4f}", f"{diferencia:.4f}", "SI" if diferencia <= 3 * error else "NO"]
    print(f"  [{juego.id}] {n} partidas: promedio {promedio:+.4f} vs V0 {float(v0):+.4f} "
          f"(error estándar {error:.4f})")
    return resumen, partidas


# ---------- Experimento 3 ----------------------------------------------------

def experimento3(juego, n, semilla):
    mm = Minimax(juego, memo=True)
    resumen, partidas = [], []
    for tipo_pnj in TIPOS_PNJ:
        for tipo_persona in TIPOS_PERSONA:
            maestro = random.Random(semilla)       # misma secuencia de dados en cada combinación
            cuenta = {1: 0, 0: 0, -1: 0}
            for i in range(1, n + 1):
                s_dados = maestro.getrandbits(32)
                s_azar = maestro.getrandbits(32)
                rng_azar = random.Random(s_azar)
                persona = crear_jugador(tipo_persona, juego, mm, rng_azar)
                pnj = crear_jugador(tipo_pnj, juego, mm, rng_azar)
                r = jugar_partida(juego, persona, pnj, random.Random(s_dados))
                cuenta[r.utilidad] += 1
                partidas.append([juego.id, tipo_pnj, tipo_persona, i, r.utilidad])
            prom = (cuenta[1] - cuenta[-1]) / n
            resumen.append([juego.id, tipo_pnj, tipo_persona, n, cuenta[1], cuenta[0], cuenta[-1],
                            f"{100 * cuenta[1] / n:.1f}", f"{prom:+.3f}"])
            print(f"  [{juego.id}] PNJ {tipo_pnj:<7} vs persona {tipo_persona:<5}: "
                  f"{cuenta[1]} victorias, {cuenta[0]} empates, {cuenta[-1]} derrotas")
    return resumen, partidas


# ---------- Árbol de los dos últimos turnos de una partida real ---------------

def arbol_ultimos_turnos(juego, semilla, carpeta):
    """Juega una partida (PNJ minimax contra persona voraz) y escribe el árbol de los
    dos últimos turnos (turno 5 de la persona y turno 6 del PNJ). Si la partida con la
    semilla dada termina antes del turno 5, prueba con la siguiente semilla."""
    mm = Minimax(juego, memo=True)
    for s in range(semilla, semilla + 500):
        r = jugar_partida(juego, JugadorVoraz(juego), JugadorMinimax(juego, minimax=mm), random.Random(s))
        if len(r.turnos) >= 5:
            break
    estado = r.turnos[4].estado_antes
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, f"arbol_{juego.id}_ultimos_2_turnos.txt")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(f"Partida real de {juego.nombre} (semilla {s}, persona voraz vs PNJ minimax)\n")
        for t in r.turnos:
            f.write(f"  turno {t.numero} ({juego.nombre_persona if t.quien != PNJ else juego.nombre_pnj}): "
                    f"{t.decision.accion}  ->  {t.resultado.texto}\n")
        f.write(f"Resultado final: {juego.motivo_final(r.estado_final)} (utilidad {r.utilidad})\n\n")
        f.write("Árbol de los dos últimos turnos, desde el estado antes del turno 5.\n")
        f.write("MAX = decide el PNJ, MIN = decide la persona, Q = valor esperado de la acción, V = valor del nodo.\n\n")
        f.write(arbol_texto(juego, estado) + "\n")
    print(f"  [{juego.id}] árbol escrito en {ruta} (semilla {s})")
    return ruta


# ---------- Todo junto --------------------------------------------------------

def ejecutar_todo(juegos, n2, n3, semilla, carpeta):
    r1, a1, r2, p2, r3, p3 = [], [], [], [], [], []
    print("Experimento 1: valor del estado inicial")
    for j in juegos:
        res, acc = experimento1(j)
        r1 += res
        a1 += acc
    print(f"Experimento 2: minimax contra minimax ({n2} partidas por juego)")
    for j in juegos:
        res, par = experimento2(j, n2, semilla)
        r2.append(res)
        p2 += par
    print(f"Experimento 3: tres PNJ contra dos personas ({n3} partidas por combinación)")
    for j in juegos:
        res, par = experimento3(j, n3, semilla)
        r3 += res
        p3 += par
    print("Árboles de los dos últimos turnos")
    for j in juegos:
        arbol_ultimos_turnos(j, semilla, carpeta)

    escribir_csv(os.path.join(carpeta, "exp1_resumen.csv"),
                 ["juego", "modo", "valor_estado_inicial", "valor_decimal", "nodos_totales", "nodos_max",
                  "nodos_min", "nodos_azar", "hojas", "aciertos_memo", "segundos", "ventaja"], r1)
    escribir_csv(os.path.join(carpeta, "exp1_acciones.csv"),
                 ["juego", "primera_accion_persona", "valor", "valor_decimal", "es_la_mejor"], a1)
    escribir_csv(os.path.join(carpeta, "exp2_resumen.csv"),
                 ["juego", "partidas", "victorias_pnj", "empates", "derrotas_pnj", "promedio", "valor_teorico",
                  "valor_teorico_decimal", "error_estandar", "diferencia", "dentro_de_3_errores"], r2)
    escribir_csv(os.path.join(carpeta, "exp2_partidas.csv"),
                 ["juego", "partida", "semilla_dados", "resultado"], p2)
    escribir_csv(os.path.join(carpeta, "exp3_resumen.csv"),
                 ["juego", "pnj", "persona", "partidas", "victorias_pnj", "empates", "derrotas_pnj",
                  "porcentaje_victorias_pnj", "promedio"], r3)
    escribir_csv(os.path.join(carpeta, "exp3_partidas.csv"),
                 ["juego", "pnj", "persona", "partida", "resultado"], p3)
    print(f"\nCSV guardados en la carpeta '{carpeta}'.")
