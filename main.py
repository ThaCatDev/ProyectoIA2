"""
main.py - Punto de entrada.

  python main.py jugar [--juego cripta|dragon] [--semilla N] [--memo]
  python main.py experimentos [--n2 10000] [--n3 1000] [--semilla 2026] [--salida resultados]
  python main.py pruebas
"""
import argparse
import random
import sys

from consola import JugadorHumano, ObservadorConsola, SalirDelJuego, intro
from cripta import Cripta
from dragon import Dragon
from experimentos import ejecutar_todo
from jugadores import JugadorAzar, JugadorMinimax, JugadorVoraz
from minimax import Minimax
from partida import jugar_partida

JUEGOS = {"cripta": Cripta, "dragon": Dragon}


def elegir_juego(nombre):
    if nombre:
        return JUEGOS[nombre]()
    print("Escenarios:\n  1) La cripta del nigromante\n  2) La guarida del dragón")
    while True:
        op = input("Elige (1/2): ").strip()
        if op in ("1", "2"):
            return JUEGOS["cripta" if op == "1" else "dragon"]()


def comando_jugar(args):
    juego = elegir_juego(args.juego)
    semilla = args.semilla if args.semilla is not None else random.randrange(10 ** 6)
    rng = random.Random(semilla)
    mm = Minimax(juego, memo=args.memo)

    def crear(tipo):
        return {"humano": lambda: JugadorHumano(juego),
                "minimax": lambda: JugadorMinimax(juego, minimax=mm),
                "voraz": lambda: JugadorVoraz(juego),
                "azar": lambda: JugadorAzar(juego, random.Random(semilla + 1))}[tipo]()

    intro(juego)
    print(f"\nSemilla de los dados: {semilla}   |   minimax {'CON' if args.memo else 'SIN'} memoria")
    try:
        jugar_partida(juego, crear(args.persona), crear(args.pnj), rng, ObservadorConsola(juego, semilla))
    except SalirDelJuego:
        print("\nPartida abandonada.")


def comando_experimentos(args):
    juegos = [JUEGOS[n]() for n in (["cripta", "dragon"] if not args.juego else [args.juego])]
    ejecutar_todo(juegos, args.n2, args.n3, args.semilla, args.salida)


def comando_pruebas(_):
    import pruebas
    sys.exit(0 if pruebas.ejecutar() else 1)


def main():
    p = argparse.ArgumentParser(description="Juego de rol con minimax con decisiones aleatorias")
    sub = p.add_subparsers(dest="comando")

    j = sub.add_parser("jugar", help="jugar una partida")
    j.add_argument("--juego", choices=JUEGOS)
    j.add_argument("--semilla", type=int, help="semilla de los dados (para repetir una partida)")
    j.add_argument("--memo", action="store_true", help="minimax con memoria (más rápido, mismos valores)")
    j.add_argument("--persona", choices=["humano", "minimax", "voraz", "azar"], default="humano")
    j.add_argument("--pnj", choices=["minimax", "voraz", "azar"], default="minimax")
    j.set_defaults(f=comando_jugar)

    e = sub.add_parser("experimentos", help="correr los tres experimentos y guardar los CSV")
    e.add_argument("--juego", choices=JUEGOS, help="por defecto, los dos")
    e.add_argument("--n2", type=int, default=10000, help="partidas del experimento 2")
    e.add_argument("--n3", type=int, default=1000, help="partidas por combinación del experimento 3")
    e.add_argument("--semilla", type=int, default=2026)
    e.add_argument("--salida", default="resultados")
    e.set_defaults(f=comando_experimentos)

    t = sub.add_parser("pruebas", help="pruebas de las reglas y del minimax")
    t.set_defaults(f=comando_pruebas)

    args = p.parse_args()
    if not args.comando:
        args = p.parse_args(["jugar"])
    args.f(args)


if __name__ == "__main__":
    main()
