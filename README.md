# Juego de rol con minimax con decisiones aleatorias

Universidad del Valle - Introducción a la Inteligencia Artificial.
Escenarios elegidos: **Opción 1 (La cripta del nigromante)** y **Opción 3 (La guarida del dragón)**.

Solo usa la biblioteca estándar de Python 3.9+ (no hay que instalar nada).

## Cómo ejecutar

```bash
python main.py jugar                         # menú para elegir escenario y jugar tú
python main.py jugar --juego cripta --semilla 42
python main.py jugar --juego dragon --semilla 7 --memo     # minimax con memoria
python main.py jugar --juego dragon --persona voraz        # ver una partida simulada
python main.py experimentos                  # los 3 experimentos (10 000 + 1 000 partidas)
python main.py experimentos --n2 2000 --n3 200 --salida prueba    # versión rápida
python main.py pruebas                       # pruebas de reglas y minimax
```

* `--semilla N` fija los dados: la misma semilla y las mismas decisiones dan la misma partida.
* `--memo` solo acelera el minimax: los valores son idénticos al minimax puro.
* Los experimentos escriben en la carpeta `resultados/` (CSV y los árboles de los dos últimos turnos).

## Archivos (cada uno con una sola responsabilidad)

| Archivo | Qué hace |
|---|---|
| `reglas.py` | Reglas comunes: 6 turnos, dados d4/d6, `Accion`, `Resultado`, fusionar y sortear ramas de azar |
| `juego_base.py` | Interfaz que cumple todo escenario (estado, acciones legales, resultados, fin, utilidad) |
| `cripta.py` | Opción 1: estado, acciones y final de la cripta |
| `dragon.py` | Opción 3: estado, mapa, acciones y final del dragón |
| `minimax.py` | Algoritmo: nodos MAX, MIN y AZAR, probabilidades exactas (`Fraction`), conteo de nodos |
| `jugadores.py` | Jugadores automáticos: minimax, voraz y azar |
| `partida.py` | Bucle de una partida completa con dados con semilla |
| `consola.py` | Interfaz de texto: pantalla, jugador humano, árbol en texto |
| `experimentos.py` | Experimentos 1, 2 y 3 y salida en CSV |
| `pruebas.py` | Pruebas (incluye el ejemplo de la sección 3.1 del enunciado) |
| `main.py` | Punto de entrada |

## Resultados generados (`resultados/`)

* `exp1_resumen.csv`, `exp1_acciones.csv`: valor del estado inicial y de cada primera acción.
* `exp2_resumen.csv`, `exp2_partidas.csv`: minimax contra minimax (10 000 partidas por juego).
* `exp3_resumen.csv`, `exp3_partidas.csv`: tres PNJ contra dos personas simuladas (1 000 por combinación).
* `arbol_*_ultimos_2_turnos.txt`: árbol de los dos últimos turnos de una partida real, para comparar con el cálculo a mano.
