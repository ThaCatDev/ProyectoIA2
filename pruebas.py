"""
pruebas.py - Comprobaciones rápidas de las reglas y del minimax.
Se ejecutan con:  python main.py pruebas
"""
import random
from fractions import Fraction

import cripta as cr
import dragon as dr
from jugadores import JugadorAzar, JugadorMinimax, JugadorVoraz
from minimax import Minimax, escoger
from partida import jugar_partida
from reglas import PERSONA, PNJ, Accion


def prueba_ejemplo_del_pdf():
    """Sección 3.1 del enunciado: turno 6, paladín 10 PV, nigromante 7 PV."""
    j = cr.Cripta()
    e = cr.EstadoCripta(5, 10, 7, False, False, False, True)
    valores, _, _ = Minimax(j).evaluar(e)
    obtenido = {a.nombre: v for a, v in valores}
    assert obtenido == {cr.ESCUDO: -1, cr.RAYO: Fraction(-1, 4), cr.MALDICION: 0, cr.DRENAR: Fraction(1, 2)}, obtenido
    assert escoger(valores, True).nombre == cr.DRENAR


def prueba_escudo_cripta():
    j = cr.Cripta()
    # nigromante (turno impar) ataca a un paladín con escudo
    e = cr.EstadoCripta(1, 12, 11, True, False, True, True)
    # Maldición: d6 4+ -> 6 de daño reducido a 3 y escudo gastado; si falla, el escudo se conserva
    hijos = dict(j.resultados(e, Accion(cr.MALDICION)))
    assert hijos[cr.EstadoCripta(2, 9, 11, False, False, True, True)] == Fraction(1, 2)
    assert hijos[cr.EstadoCripta(2, 12, 11, True, False, True, True)] == Fraction(1, 2)
    # Rayo: d4 de 1 a 3 queda en 0 de daño y gasta el escudo; 4 hace 1 de daño
    hijos = dict(j.resultados(e, Accion(cr.RAYO)))
    assert hijos[cr.EstadoCripta(2, 12, 11, False, False, True, True)] == Fraction(3, 4)
    assert hijos[cr.EstadoCripta(2, 11, 11, False, False, True, True)] == Fraction(1, 4)
    # con el escudo activo, Escudo no es legal
    assert Accion(cr.ESCUDO) not in j.acciones_legales(cr.EstadoCripta(0, 12, 11, True, False, True, True))


def prueba_curas_con_tope_y_una_vez():
    j = cr.Cripta()
    e = cr.EstadoCripta(0, 10, 11, False, False, True, True)
    hijos = dict(j.resultados(e, Accion(cr.POCION)))
    assert hijos == {cr.EstadoCripta(1, 12, 11, False, False, False, True): 1}   # nunca pasa de 12
    e2 = cr.EstadoCripta(0, 12, 11, False, False, False, True)
    assert Accion(cr.POCION) not in j.acciones_legales(e2)
    # Drenar cura el daño real causado: paladín con escudo, nigromante con 5 PV
    e3 = cr.EstadoCripta(1, 12, 5, True, False, True, True)
    hijos = dict(j.resultados(e3, Accion(cr.DRENAR)))
    assert hijos[cr.EstadoCripta(2, 11, 6, False, False, True, False)] == Fraction(1, 4)   # d4=4: daño real 1


def prueba_dragon_probabilidades():
    j = dr.Dragon()
    base = dr.EstadoDragon(1, 2, 2, 0, False, frozenset({2}), False)    # turno del guardián, misma sala
    cap = lambda e, a: sum(p for h, p in j.resultados(e, Accion(a)) if h.capturado)
    assert cap(base, dr.ATRAPAR) == Fraction(2, 3)
    assert cap(base._replace(escondido=True), dr.ATRAPAR) == Fraction(1, 3)
    vecina = base._replace(sala_guardian=1)
    assert cap(vecina, dr.LANZAR_RED) == Fraction(1, 2)
    assert cap(vecina._replace(escondido=True), dr.LANZAR_RED) == Fraction(1, 6)
    assert Accion(dr.ATRAPAR) not in j.acciones_legales(vecina)
    assert Accion(dr.LANZAR_RED) not in j.acciones_legales(base)


def prueba_dragon_movimientos_y_fin():
    j = dr.Dragon()
    e = j.estado_inicial()
    assert [a.destino for a in j.acciones_legales(e) if a.nombre == dr.CORRER] == [4]
    e2 = e._replace(sala_picaro=2)
    assert [a.destino for a in j.acciones_legales(e2) if a.nombre == dr.CORRER] == [3, 5]
    # Caminar a la sala 2: recoge 2 puntos; el ruido sube con probabilidad 1/3
    hijos = dict(j.resultados(e, Accion(dr.CAMINAR, 2)))
    assert sum(p for h, p in hijos.items() if h.ruido == 1) == Fraction(1, 3)
    assert all(h.recogidos == frozenset({2}) for h in hijos)
    # Correr solo recoge el tesoro de la sala de llegada y sube el ruido siempre
    (h, p), = j.resultados(e, Accion(dr.CORRER, 4))
    assert p == 1 and h.recogidos == frozenset({4}) and h.ruido == 1
    # ruido 3 -> gana el guardián; 6 turnos con 3 puntos -> gana el pícaro
    assert j.es_terminal(e._replace(ruido=3)) and j.utilidad(e._replace(ruido=3)) == 1
    fin = e._replace(turno=6, recogidos=frozenset({2, 3}))
    assert j.es_terminal(fin) and j.utilidad(fin) == -1
    assert j.utilidad(e._replace(turno=6, recogidos=frozenset({2}))) == 1


def prueba_probabilidades_suman_uno():
    for juego in (cr.Cripta(), dr.Dragon()):
        for semilla in range(30):
            rng = random.Random(semilla)
            e = juego.estado_inicial()
            while not juego.es_terminal(e):
                for a in juego.acciones_legales(e):
                    assert sum(r.prob for r in juego.resultados_crudos(e, a)) == 1
                    assert sum(p for _, p in juego.resultados(e, a)) == 1
                e = juego.resultados(e, rng.choice(juego.acciones_legales(e)))[0][0]


def prueba_memo_igual_a_sin_memo():
    for juego in (cr.Cripta(), dr.Dragon()):
        e = juego.estado_inicial()
        rng = random.Random(7)
        for _ in range(2):                  # avanza 2 turnos para que sin memo sea rápido
            e = juego.resultados(e, rng.choice(juego.acciones_legales(e)))[0][0]
        a = Minimax(juego, memo=False).evaluar(e)[0]
        b = Minimax(juego, memo=True).evaluar(e)[0]
        assert a == b


def prueba_semilla_repetible():
    for juego in (cr.Cripta(), dr.Dragon()):
        mm = Minimax(juego, memo=True)
        def una(semilla):
            r = jugar_partida(juego, JugadorVoraz(juego), JugadorMinimax(juego, minimax=mm), random.Random(semilla))
            return [(t.decision.accion, t.resultado.cara) for t in r.turnos], r.utilidad
        assert una(5) == una(5)


PRUEBAS = [prueba_ejemplo_del_pdf, prueba_escudo_cripta, prueba_curas_con_tope_y_una_vez,
           prueba_dragon_probabilidades, prueba_dragon_movimientos_y_fin,
           prueba_probabilidades_suman_uno, prueba_memo_igual_a_sin_memo, prueba_semilla_repetible]


def ejecutar() -> bool:
    todo_bien = True
    for p in PRUEBAS:
        try:
            p()
            print(f"  OK     {p.__name__}")
        except AssertionError as err:
            todo_bien = False
            print(f"  FALLÓ  {p.__name__}  {err}")
    print("Todas las pruebas pasaron." if todo_bien else "Hay pruebas que fallaron.")
    return todo_bien


if __name__ == "__main__":
    ejecutar()
