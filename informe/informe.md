# Universidad del Valle
## Escuela de Ingeniería de Sistemas y Computación
### Introducción a la Inteligencia Artificial

<br><br><br>

# Proyecto: juego de rol con minimax con decisiones aleatorias

<br><br><br>

**Integrantes:**

- ______________________________
- ______________________________
- ______________________________

<br><br>

**Fecha de entrega:** 12 de diciembre

<br><br><br>

---

# 1. Opción elegida

Se eligieron **dos** de las tres opciones propuestas:

- **Opción 1: La cripta del nigromante** (Paladín vs Nigromante).
- **Opción 3: La guarida del dragón** (Pícaro vs Guardián).

En ambos escenarios la partida dura **máximo 6 turnos** (tres de la persona y tres del PNJ, alternados, empieza la persona). El PNJ decide con **minimax con decisiones aleatorias** (expectiminimax) y busca **siempre hasta el final de la partida**, sin cortar por profundidad ni usar función de evaluación. La utilidad se mide desde el punto de vista del PNJ: **+1** si gana el PNJ, **-1** si gana la persona y **0** si hay empate.

---

# 2. Representación del estado

El estado es inmutable (`NamedTuple`) e incluye el campo `turno` = turnos ya jugados (0..6). Turno par (0, 2, 4) juega la persona; turno impar (1, 3, 5) juega el PNJ.

## 2.1 La cripta del nigromante — `EstadoCripta`

| Campo | Tipo | Significado |
|---|---|---|
| `turno` | entero | Turnos ya jugados (0..6) |
| `pv_paladin` | entero | Puntos de vida del paladín (0..12) |
| `pv_nigromante` | entero | Puntos de vida del nigromante (0..11) |
| `escudo_paladin` | booleano | El paladín tiene escudo activo |
| `escudo_nigromante` | booleano | El nigromante tiene escudo activo |
| `pocion` | booleano | El paladín aún tiene la poción (una vez) |
| `drenar` | booleano | El nigromante aún tiene Drenar vida (una vez) |

Estado inicial: `EstadoCripta(0, 12, 11, False, False, True, True)`.

## 2.2 La guarida del dragón — `EstadoDragon`

| Campo | Tipo | Significado |
|---|---|---|
| `turno` | entero | Turnos ya jugados (0..6) |
| `sala_picaro` | entero | Sala donde está el pícaro (1..5) |
| `sala_guardian` | entero | Sala donde está el guardián (1..5) |
| `ruido` | entero | Nivel de ruido (0..3) |
| `escondido` | booleano | El pícaro está escondido |
| `recogidos` | conjunto inmutable | Salas cuyo tesoro ya se recogió |
| `capturado` | booleano | El guardián capturó al pícaro |

Estado inicial: `EstadoDragon(0, 1, 3, 0, False, frozenset(), False)`.

Mapa (aristas): 1-2, 1-3, 2-4, 3-4, 4-5. Tesoros: sala 2 = 2, sala 3 = 1, sala 4 = 1, sala 5 = 1.

---

# 3. Nodos de azar y sus probabilidades

El árbol de juego tiene tres tipos de nodo:

| Nodo | Quién decide | Valor del nodo |
|---|---|---|
| **MAX** | El PNJ | El mayor valor entre sus hijos |
| **MIN** | La persona (juega lo mejor posible) | El menor valor entre sus hijos |
| **AZAR** | El dado | Σ P(r) · V(s') sobre los resultados r |

La fórmula usada es:

- V(s) = utilidad(s) si la partida terminó.
- V(s) = maxₐ Q(s, a) si juega el PNJ.
- V(s) = minₐ Q(s, a) si juega la persona.
- Q(s, a) = Σᵣ P(r) · V(s').

## 3.1 Dados y probabilidades exactas

- **d4**: 4 caras, cada una con probabilidad **1/4**.
- **d6**: 6 caras, cada una con probabilidad **1/6**.
- Las probabilidades se representan con `fractions.Fraction` (exactas); **no se estiman lanzando dados al azar**.
- Las ramas que dejan el **mismo estado** se fusionan sumando sus probabilidades. Por ejemplo, «d6: 4 o más» es una sola rama de probabilidad **1/2** (3/6); «d6: 1 o 2» es **1/3**.

## 3.2 Ejemplo de fusión (Cripta, Maldición)

La Maldición lanza un d6: con 4, 5 o 6 hace 6 de daño; con 1, 2 o 3 no pasa nada. Las 6 caras se agrupan en dos ramas:

- P(4, 5 o 6) = 3/6 = **1/2** → el rival recibe 6 de daño.
- P(1, 2 o 3) = 3/6 = **1/2** → no pasa nada.

Si el paladín tiene escudo, el daño de 6 se reduce a 3 y el escudo se gasta; si la Maldición falla, el escudo se conserva (el escudo solo se gasta si el daño bruto es mayor que 0).

---

# 4. Árbol de los dos últimos turnos de una partida real

Para cada uno de los dos escenarios elegidos se tomó una partida real con semilla fija (persona voraz contra PNJ minimax) y se calculó a mano el árbol de los dos últimos turnos, es decir, el turno 5 (decide la persona) y el turno 6 (decide el PNJ), partiendo del estado **antes del turno 5**. Los valores se contrastaron con la salida del programa.

**Notación (vale para ambos árboles)**

| Símbolo | Significado |
|---|---|
| `MIN` | Nodo donde decide la persona. Su valor `V` es el **menor** `Q` de sus acciones |
| `MAX` | Nodo donde decide el PNJ. Su valor `V` es el **mayor** `Q` de sus acciones |
| `(azar dX)` | Acción con dado. Su `Q` es la suma de (probabilidad × valor del hijo) |
| `(sin dado)` | Acción sin dado. Su `Q` es el valor del único hijo |
| `p=...` | Probabilidad de la rama, seguida del resultado del dado que la produce |
| `●` y `→` | Hoja (fin de la partida) y su utilidad para el PNJ: **+1** gana el PNJ, **-1** gana la persona, **0** empate |

---

## 4.1 Opción 1: La cripta del nigromante (semilla 2026)

### 4.1.1 Partida real

| Turno | Quién | Acción | Resultado |
|---|---|---|---|
| 1 | Paladín | Golpe sagrado | el ataque falla |
| 2 | Nigromante | Maldición | el ataque falla |
| 3 | Paladín | Golpe sagrado | el nigromante recibe 6 de daño |
| 4 | Nigromante | Drenar vida | el paladín pierde 1 PV y el nigromante recupera 1 |
| 5 | Paladín | Golpe sagrado | el ataque falla |
| 6 | Nigromante | Maldición | el paladín recibe 6 de daño |

Resultado final: pasaron los 6 turnos (5 PV del paladín contra 6 del nigromante), **utilidad +1** (gana el PNJ).

Estado antes del turno 5: paladín 11 PV, nigromante 6 PV, poción disponible y Drenar vida ya gastado (el nigromante solo tiene Rayo, Maldición y Escudo).

### 4.1.2 Árbol

Notación del estado: `P` y `N` son los PV del paladín y del nigromante; `(E)` indica escudo activo. Reglas que intervienen: si nadie llega a 0 PV, gana quien tenga más PV tras el turno 6; el escudo reduce el siguiente daño en 3 (mínimo 0) y se gasta; la poción cura d4+2 con tope de 12 PV.

```
MIN  P11 · N6                                                    V = -1
│
├─ Escudo  (sin dado)                                            Q = -1
│  └─ MAX  P11(E) · N6                                           V = -1
│     ├─ Escudo  (sin dado)                                      Q = -1
│     │  └─ ● P11(E) · N6(E)                                     → -1
│     ├─ Rayo  (azar d4)                                         Q = -1
│     │  ├─ p=3/4  d4=1,2,3 (daño 0, se gasta el escudo)
│     │  │  └─ ● P11 · N6                                        → -1
│     │  └─ p=1/4  d4=4 (daño 1)
│     │     └─ ● P10 · N6                                        → -1
│     └─ Maldición  (azar d6)                                    Q = -1
│        ├─ p=1/2  d6=1,2,3 (falla)
│        │  └─ ● P11(E) · N6                                     → -1
│        └─ p=1/2  d6=4,5,6 (acierta: 6 de daño menos 3)
│           └─ ● P8 · N6                                         → -1
│
├─ Espada  (azar d4: daño al nigromante)                         Q = -7/8
│  │
│  ├─ p=1/4  d4=1 (N queda en 5)
│  │  └─ MAX  P11 · N5                                           V = -1/2
│  │     ├─ Escudo  (sin dado)                                   Q = -1
│  │     │  └─ ● P11 · N5(E)                                     → -1
│  │     ├─ Rayo  (azar d4)                                      Q = -1
│  │     │  ├─ p=1/4  d4=1  ● P10 · N5                           → -1
│  │     │  ├─ p=1/4  d4=2  ● P9  · N5                           → -1
│  │     │  ├─ p=1/4  d4=3  ● P8  · N5                           → -1
│  │     │  └─ p=1/4  d4=4  ● P7  · N5                           → -1
│  │     └─ Maldición  (azar d6)                                 Q = -1/2
│  │        ├─ p=1/2  d6=1,2,3 (falla)    ● P11 · N5             → -1
│  │        └─ p=1/2  d6=4,5,6 (acierta)  ● P5  · N5             →  0
│  │
│  ├─ p=1/4  d4=2 (N queda en 4)
│  │  └─ MAX  P11 · N4                                           V = -1
│  │     ├─ Escudo  (sin dado)                                   Q = -1
│  │     │  └─ ● P11 · N4(E)                                     → -1
│  │     ├─ Rayo  (azar d4)                                      Q = -1
│  │     │  ├─ p=1/4  d4=1  ● P10 · N4                           → -1
│  │     │  ├─ p=1/4  d4=2  ● P9  · N4                           → -1
│  │     │  ├─ p=1/4  d4=3  ● P8  · N4                           → -1
│  │     │  └─ p=1/4  d4=4  ● P7  · N4                           → -1
│  │     └─ Maldición  (azar d6)                                 Q = -1
│  │        ├─ p=1/2  d6=1,2,3 (falla)    ● P11 · N4             → -1
│  │        └─ p=1/2  d6=4,5,6 (acierta)  ● P5  · N4             → -1
│  │
│  ├─ p=1/4  d4=3 (N queda en 3)
│  │  └─ MAX  P11 · N3                                           V = -1
│  │     ├─ Escudo  (sin dado)                                   Q = -1
│  │     │  └─ ● P11 · N3(E)                                     → -1
│  │     ├─ Rayo  (azar d4)                                      Q = -1
│  │     │  ├─ p=1/4  d4=1  ● P10 · N3                           → -1
│  │     │  ├─ p=1/4  d4=2  ● P9  · N3                           → -1
│  │     │  ├─ p=1/4  d4=3  ● P8  · N3                           → -1
│  │     │  └─ p=1/4  d4=4  ● P7  · N3                           → -1
│  │     └─ Maldición  (azar d6)                                 Q = -1
│  │        ├─ p=1/2  d6=1,2,3 (falla)    ● P11 · N3             → -1
│  │        └─ p=1/2  d6=4,5,6 (acierta)  ● P5  · N3             → -1
│  │
│  └─ p=1/4  d4=4 (N queda en 2)
│     └─ MAX  P11 · N2                                           V = -1
│        ├─ Escudo  (sin dado)                                   Q = -1
│        │  └─ ● P11 · N2(E)                                     → -1
│        ├─ Rayo  (azar d4)                                      Q = -1
│        │  ├─ p=1/4  d4=1  ● P10 · N2                           → -1
│        │  ├─ p=1/4  d4=2  ● P9  · N2                           → -1
│        │  ├─ p=1/4  d4=3  ● P8  · N2                           → -1
│        │  └─ p=1/4  d4=4  ● P7  · N2                           → -1
│        └─ Maldición  (azar d6)                                 Q = -1
│           ├─ p=1/2  d6=1,2,3 (falla)    ● P11 · N2             → -1
│           └─ p=1/2  d6=4,5,6 (acierta)  ● P5  · N2             → -1
│
├─ Golpe sagrado  (azar d6)                                      Q = -1/2
│  │
│  ├─ p=1/2  d6=4,5,6 (acierta: 6 de daño, N llega a 0)
│  │  └─ ● P11 · N0  (el nigromante pierde de inmediato)         → -1
│  │
│  └─ p=1/2  d6=1,2,3 (falla: no pasa nada)
│     └─ MAX  P11 · N6                                           V = 0
│        ├─ Escudo  (sin dado)                                   Q = -1
│        │  └─ ● P11 · N6(E)                                     → -1
│        ├─ Rayo  (azar d4)                                      Q = -1
│        │  ├─ p=1/4  d4=1  ● P10 · N6                           → -1
│        │  ├─ p=1/4  d4=2  ● P9  · N6                           → -1
│        │  ├─ p=1/4  d4=3  ● P8  · N6                           → -1
│        │  └─ p=1/4  d4=4  ● P7  · N6                           → -1
│        └─ Maldición  (azar d6)                                 Q = 0
│           ├─ p=1/2  d6=1,2,3 (falla)    ● P11 · N6             → -1
│           └─ p=1/2  d6=4,5,6 (acierta)  ● P5  · N6             → +1
│
└─ Poción  (azar d4: cura 3 a 6)                                 Q = -1/2
   └─ p=1  d4=1,2,3,4 (P sube a 12, tope; los 4 resultados dan el mismo estado)
      └─ MAX  P12 · N6  (poción ya usada)                        V = -1/2
         ├─ Escudo  (sin dado)                                   Q = -1
         │  └─ ● P12 · N6(E)                                     → -1
         ├─ Rayo  (azar d4)                                      Q = -1
         │  ├─ p=1/4  d4=1  ● P11 · N6                           → -1
         │  ├─ p=1/4  d4=2  ● P10 · N6                           → -1
         │  ├─ p=1/4  d4=3  ● P9  · N6                           → -1
         │  └─ p=1/4  d4=4  ● P8  · N6                           → -1
         └─ Maldición  (azar d6)                                 Q = -1/2
            ├─ p=1/2  d6=1,2,3 (falla)    ● P12 · N6             → -1
            └─ p=1/2  d6=4,5,6 (acierta)  ● P6  · N6             →  0
```

### 4.1.3 Cálculos a mano

**Nodos MAX del turno 6** (se toma el mayor `Q`):

| Nodo | Q Escudo | Q Rayo | Q Maldición | V (máximo) |
|---|---|---|---|---|
| Escudo → P11(E) · N6 | -1 | -1 | -1 | **-1** |
| Espada, d4=1 → P11 · N5 | -1 | -1 | 1/2·(-1) + 1/2·0 = -1/2 | **-1/2** |
| Espada, d4=2 → P11 · N4 | -1 | -1 | -1 | **-1** |
| Espada, d4=3 → P11 · N3 | -1 | -1 | -1 | **-1** |
| Espada, d4=4 → P11 · N2 | -1 | -1 | -1 | **-1** |
| Golpe sagrado falla → P11 · N6 | -1 | -1 | 1/2·(-1) + 1/2·(+1) = 0 | **0** |
| Poción → P12 · N6 | -1 | -1 | 1/2·(-1) + 1/2·0 = -1/2 | **-1/2** |

Los `Q` del Rayo valen -1 porque sus 4 hojas valen -1 (cada una con p=1/4).

**Acciones del paladín (turno 5):**

- `Q(Escudo) = V(MAX) = -1`
- `Q(Espada) = 1/4·(-1/2) + 1/4·(-1) + 1/4·(-1) + 1/4·(-1) = -1/8 - 3/4 = -7/8`
- `Q(Golpe sagrado) = 1/2·(-1) + 1/2·(0) = -1/2`
- `Q(Poción) = 1·(-1/2) = -1/2`

**Raíz (MIN):** `V = min(-1, -7/8, -1/2, -1/2) = -1`.

### 4.1.4 Lectura

La mejor jugada de la persona era **Escudo** (`Q = -1`): con ella el PNJ pierde en todas las ramas. El paladín simulado, que es voraz, jugó **Golpe sagrado** (`Q = -1/2`) y falló, con lo que llegó al nodo `MAX P11 · N6` (`V = 0`). Ahí el nigromante escogió **Maldición**, el mayor `Q` (0, frente a -1 de Escudo y Rayo), y acertó con d6 = 4, 5 o 6, por lo que ganó por 6 PV contra 5.

---

## 4.2 Opción 3: La guarida del dragón (semilla 2027)

### 4.2.1 Partida real

Mapa de salas (tesoro entre paréntesis): `1 — 2 (2)`, `1 — 3 (1)`, `2 — 4 (1)`, `3 — 4`, `4 — 5 (1)`. La sala 1 es la entrada y no tiene tesoro.

| Turno | Quién | Acción | Resultado |
|---|---|---|---|
| 1 | Pícaro | Caminar → sala 2 | camina haciendo ruido (recoge 2 de tesoro) |
| 2 | Guardián | Patrullar → sala 4 | patrulla |
| 3 | Pícaro | Caminar → sala 4 | camina sin hacer ruido (recoge 1 de tesoro) |
| 4 | Guardián | Atrapar | falla |
| 5 | Pícaro | Caminar → sala 3 | camina haciendo ruido (recoge 1 de tesoro) |
| 6 | Guardián | Lanzar red | ¡captura al pícaro! |

Resultado final: el guardián capturó al pícaro, **utilidad +1** (gana el PNJ).

Estado antes del turno 5: pícaro en la sala 4, guardián en la sala 4, ruido 1, 3 puntos de tesoro (salas 2 y 4).

### 4.2.2 Árbol

Notación del estado: `Pí` pícaro, `G` guardián, `S` sala, `R` ruido y `T` puntos de tesoro con las salas donde se recogieron entre corchetes. Reglas que intervienen:

- **Caminar:** va a una sala vecina; con d6 de 1 o 2 el ruido sube 1 (probabilidad 1/3).
- **Correr:** va a una sala a exactamente 2 pasos y el ruido sube 1 (sin dado).
- **Atrapar:** misma sala; con el pícaro visible, d6 de 3 o más; con el pícaro oculto, d6 de 5 o más.
- **Lanzar red:** pícaro en una sala vecina; con el pícaro visible, d6 de 4 o más.
- **Fin de la partida:** si el guardián captura al pícaro gana el guardián; si el ruido llega a 3 gana el guardián; tras 6 turnos gana el pícaro solo si tiene 3 o más puntos de tesoro. El tesoro y el ruido no cambian en el turno 6, por eso `T` y `R` se mantienen en las hojas.

```
MIN  Pí S4 · G S4 · R1 · T3 [2,4]                                V = -1
│
├─ Caminar → S2  (azar d6: ruido)                                Q = 0
│  │
│  ├─ p=1/3  d6=1,2 (hace ruido: R sube a 2)
│  │  └─ MAX  Pí S2 · G S4 · R2 · T3 [2,4]                       V = 0
│  │     ├─ Patrullar → S2  (sin dado)                           Q = -1
│  │     │  └─ ● Pí S2 · G S2 · R2                               → -1
│  │     ├─ Patrullar → S3  (sin dado)                           Q = -1
│  │     │  └─ ● Pí S2 · G S3 · R2                               → -1
│  │     ├─ Patrullar → S5  (sin dado)                           Q = -1
│  │     │  └─ ● Pí S2 · G S5 · R2                               → -1
│  │     ├─ Lanzar red  (azar d6)                                Q = 0
│  │     │  ├─ p=1/2  d6=1,2,3 (falla)    ● Pí S2 · G S4 · R2    → -1
│  │     │  └─ p=1/2  d6=4,5,6 (acierta)  ● Pí S2 · G S4 · R2 · CAPTURADO   → +1
│  │     └─ Esperar  (sin dado)                                  Q = -1
│  │        └─ ● Pí S2 · G S4 · R2                               → -1
│  │
│  └─ p=2/3  d6=3,4,5,6 (sin ruido: R sigue en 1)
│     └─ MAX  Pí S2 · G S4 · R1 · T3 [2,4]                       V = 0
│        ├─ Patrullar → S2  (sin dado)                           Q = -1
│        │  └─ ● Pí S2 · G S2 · R1                               → -1
│        ├─ Patrullar → S3  (sin dado)                           Q = -1
│        │  └─ ● Pí S2 · G S3 · R1                               → -1
│        ├─ Patrullar → S5  (sin dado)                           Q = -1
│        │  └─ ● Pí S2 · G S5 · R1                               → -1
│        ├─ Lanzar red  (azar d6)                                Q = 0
│        │  ├─ p=1/2  d6=1,2,3 (falla)    ● Pí S2 · G S4 · R1    → -1
│        │  └─ p=1/2  d6=4,5,6 (acierta)  ● Pí S2 · G S4 · R1 · CAPTURADO   → +1
│        └─ Esperar  (sin dado)                                  Q = -1
│           └─ ● Pí S2 · G S4 · R1                               → -1
│
├─ Caminar → S3  (azar d6: ruido; recoge 1 de tesoro)            Q = 0
│  │
│  ├─ p=1/3  d6=1,2 (hace ruido: R sube a 2)
│  │  └─ MAX  Pí S3 · G S4 · R2 · T4 [2,3,4]                     V = 0
│  │     ├─ Patrullar → S2  (sin dado)                           Q = -1
│  │     │  └─ ● Pí S3 · G S2 · R2                               → -1
│  │     ├─ Patrullar → S3  (sin dado)                           Q = -1
│  │     │  └─ ● Pí S3 · G S3 · R2                               → -1
│  │     ├─ Patrullar → S5  (sin dado)                           Q = -1
│  │     │  └─ ● Pí S3 · G S5 · R2                               → -1
│  │     ├─ Lanzar red  (azar d6)                                Q = 0
│  │     │  ├─ p=1/2  d6=1,2,3 (falla)    ● Pí S3 · G S4 · R2    → -1
│  │     │  └─ p=1/2  d6=4,5,6 (acierta)  ● Pí S3 · G S4 · R2 · CAPTURADO   → +1
│  │     └─ Esperar  (sin dado)                                  Q = -1
│  │        └─ ● Pí S3 · G S4 · R2                               → -1
│  │
│  └─ p=2/3  d6=3,4,5,6 (sin ruido: R sigue en 1)
│     └─ MAX  Pí S3 · G S4 · R1 · T4 [2,3,4]                     V = 0
│        ├─ Patrullar → S2  (sin dado)                           Q = -1
│        │  └─ ● Pí S3 · G S2 · R1                               → -1
│        ├─ Patrullar → S3  (sin dado)                           Q = -1
│        │  └─ ● Pí S3 · G S3 · R1                               → -1
│        ├─ Patrullar → S5  (sin dado)                           Q = -1
│        │  └─ ● Pí S3 · G S5 · R1                               → -1
│        ├─ Lanzar red  (azar d6)                                Q = 0
│        │  ├─ p=1/2  d6=1,2,3 (falla)    ● Pí S3 · G S4 · R1    → -1
│        │  └─ p=1/2  d6=4,5,6 (acierta)  ● Pí S3 · G S4 · R1 · CAPTURADO   → +1
│        └─ Esperar  (sin dado)                                  Q = -1
│           └─ ● Pí S3 · G S4 · R1                               → -1
│
├─ Caminar → S5  (azar d6: ruido; recoge 1 de tesoro)            Q = 0
│  │
│  ├─ p=1/3  d6=1,2 (hace ruido: R sube a 2)
│  │  └─ MAX  Pí S5 · G S4 · R2 · T4 [2,4,5]                     V = 0
│  │     ├─ Patrullar → S2  (sin dado)                           Q = -1
│  │     │  └─ ● Pí S5 · G S2 · R2                               → -1
│  │     ├─ Patrullar → S3  (sin dado)                           Q = -1
│  │     │  └─ ● Pí S5 · G S3 · R2                               → -1
│  │     ├─ Patrullar → S5  (sin dado)                           Q = -1
│  │     │  └─ ● Pí S5 · G S5 · R2                               → -1
│  │     ├─ Lanzar red  (azar d6)                                Q = 0
│  │     │  ├─ p=1/2  d6=1,2,3 (falla)    ● Pí S5 · G S4 · R2    → -1
│  │     │  └─ p=1/2  d6=4,5,6 (acierta)  ● Pí S5 · G S4 · R2 · CAPTURADO   → +1
│  │     └─ Esperar  (sin dado)                                  Q = -1
│  │        └─ ● Pí S5 · G S4 · R2                               → -1
│  │
│  └─ p=2/3  d6=3,4,5,6 (sin ruido: R sigue en 1)
│     └─ MAX  Pí S5 · G S4 · R1 · T4 [2,4,5]                     V = 0
│        ├─ Patrullar → S2  (sin dado)                           Q = -1
│        │  └─ ● Pí S5 · G S2 · R1                               → -1
│        ├─ Patrullar → S3  (sin dado)                           Q = -1
│        │  └─ ● Pí S5 · G S3 · R1                               → -1
│        ├─ Patrullar → S5  (sin dado)                           Q = -1
│        │  └─ ● Pí S5 · G S5 · R1                               → -1
│        ├─ Lanzar red  (azar d6)                                Q = 0
│        │  ├─ p=1/2  d6=1,2,3 (falla)    ● Pí S5 · G S4 · R1    → -1
│        │  └─ p=1/2  d6=4,5,6 (acierta)  ● Pí S5 · G S4 · R1 · CAPTURADO   → +1
│        └─ Esperar  (sin dado)                                  Q = -1
│           └─ ● Pí S5 · G S4 · R1                               → -1
│
├─ Correr → S1  (sin dado: R sube a 2)                           Q = -1
│  └─ MAX  Pí S1 · G S4 · R2 · T3 [2,4]                          V = -1
│     ├─ Patrullar → S2  (sin dado)                              Q = -1
│     │  └─ ● Pí S1 · G S2 · R2                                  → -1
│     ├─ Patrullar → S3  (sin dado)                              Q = -1
│     │  └─ ● Pí S1 · G S3 · R2                                  → -1
│     ├─ Patrullar → S5  (sin dado)                              Q = -1
│     │  └─ ● Pí S1 · G S5 · R2                                  → -1
│     └─ Esperar  (sin dado)                                     Q = -1
│        └─ ● Pí S1 · G S4 · R2                                  → -1
│        (no hay Atrapar ni Lanzar red: S1 no es la sala del guardián ni vecina de S4)
│
└─ Esconderse  (sin dado)                                        Q = -1/3
   └─ MAX  Pí S4 (oculto) · G S4 · R1 · T3 [2,4]                 V = -1/3
      ├─ Patrullar → S2  (sin dado)                              Q = -1
      │  └─ ● Pí S4 (oculto) · G S2 · R1                         → -1
      ├─ Patrullar → S3  (sin dado)                              Q = -1
      │  └─ ● Pí S4 (oculto) · G S3 · R1                         → -1
      ├─ Patrullar → S5  (sin dado)                              Q = -1
      │  └─ ● Pí S4 (oculto) · G S5 · R1                         → -1
      ├─ Atrapar  (azar d6: pícaro oculto, 5 o más)              Q = -1/3
      │  ├─ p=2/3  d6=1,2,3,4 (falla)   ● Pí S4 (oculto) · G S4 · R1                → -1
      │  └─ p=1/3  d6=5,6 (acierta)     ● Pí S4 (oculto) · G S4 · R1 · CAPTURADO    → +1
      └─ Esperar  (sin dado)                                     Q = -1
         └─ ● Pí S4 (oculto) · G S4 · R1                         → -1
```

### 4.2.3 Cálculos a mano

**Nodos MAX del turno 6** (se toma el mayor `Q`; Patrullar y Esperar valen -1 en todos porque el pícaro ya tiene 3 puntos de tesoro y no lo capturan):

| Nodo | Q Patrullar | Q Lanzar red / Atrapar | Q Esperar | V (máximo) |
|---|---|---|---|---|
| Caminar → S2 (R2 o R1) | -1 | Lanzar red: 1/2·(-1) + 1/2·(+1) = 0 | -1 | **0** |
| Caminar → S3 (R2 o R1) | -1 | Lanzar red: 1/2·(-1) + 1/2·(+1) = 0 | -1 | **0** |
| Caminar → S5 (R2 o R1) | -1 | Lanzar red: 1/2·(-1) + 1/2·(+1) = 0 | -1 | **0** |
| Correr → S1 | -1 | no hay (el pícaro no está en la misma sala ni en una vecina) | -1 | **-1** |
| Esconderse (en S4) | -1 | Atrapar oculto: 2/3·(-1) + 1/3·(+1) = -1/3 | -1 | **-1/3** |

**Acciones del pícaro (turno 5):**

- `Q(Caminar → S2) = 1/3·V(R2) + 2/3·V(R1) = 1/3·0 + 2/3·0 = 0`
- `Q(Caminar → S3) = 1/3·0 + 2/3·0 = 0`
- `Q(Caminar → S5) = 1/3·0 + 2/3·0 = 0`
- `Q(Correr → S1) = V(MAX) = -1`
- `Q(Esconderse) = V(MAX) = -1/3`

**Raíz (MIN):** `V = min(0, 0, 0, -1, -1/3) = -1`.

### 4.2.4 Lectura

La mejor jugada de la persona era **Correr a la sala 1** (`Q = -1`): el ruido queda en 2, ya tiene 3 puntos de tesoro y el guardián, desde la sala 4, no puede atraparla ni lanzarle la red en el último turno, así que gana con seguridad. El pícaro simulado, que es voraz, escogió **Caminar a la sala 3** para recoger otro tesoro (`Q = 0`), y en el último turno el guardián respondió con **Lanzar red**, la única acción con `Q = 0` (las demás valen -1), y acertó con d6 = 4, 5 o 6 para capturarlo.

# 5. Resultados de los experimentos

Se ejecutaron los tres experimentos descritos en el enunciado. En todos se usó la semilla `2026` para los dados y se usó minimax con memoria (memoización) para acelerar los cálculos sin alterar los valores teóricos.

## 5.1 Experimento 1: valor del estado inicial y de la primera acción

Se calculó el valor exacto del estado inicial desde el punto de vista del PNJ (+1 gana el PNJ, -1 gana la persona) y el valor esperado de cada primera acción de la persona. Como la persona juega en el nodo raíz (MIN), busca **minimizar** el valor.

**La cripta del nigromante:**
*   **Valor del estado inicial:** `27/1024 ≈ 0.0264` (ligera ventaja del PNJ).
*   **Mejor primera acción para la persona:** `Golpe sagrado` (Q = `27/1024 ≈ 0.0264`).
*   **Valores de las otras acciones:** Poción (`67/128 ≈ 0.523`), Escudo (`59/512 ≈ 0.115`), Espada (`89/1024 ≈ 0.087`).

**La guarida del dragón:**
*   **Valor del estado inicial:** `1/18 ≈ 0.0556` (ligera ventaja del PNJ).
*   **Mejor primera acción para la persona:** `Caminar -> sala 2` y `Correr -> sala 4` (ambas Q = `1/18 ≈ 0.0556`, empate resuelto por orden de tabla a favor de Caminar -> sala 2).
*   **Valores de las otras acciones:** Caminar -> sala 3 (`10/27 ≈ 0.370`), Esconderse (`1/2 = 0.500`).

**Conclusión del Exp 1:** En ambos juegos, el estado inicial tiene un valor ligeramente positivo para el PNJ. La persona no tiene una jugada que garantice la victoria desde el inicio, pero tiene un margen de error muy pequeño (las diferencias entre acciones son fracciones).

## 5.2 Experimento 2: minimax contra minimax

Se simularon **10 000 partidas** por escenario donde la persona juega de forma perfecta (eligiendo siempre la acción de menor valor) y el PNJ usa minimax. El objetivo es comprobar que el promedio de los resultados se acerca al valor teórico del estado inicial.

| Juego | Victorias PNJ | Empates | Derrotas PNJ | Promedio | Valor Teórico | Error Estándar | Diferencia | ¿Dentro de 3 errores? |
|---|---|---|---|---|---|---|---|---|
| Cripta | 4644 | 836 | 4520 | 0.0124 | 27/1024 ≈ 0.0264 | 0.0096 | 0.0140 | **Sí** |
| Dragón | 5343 | 0 | 4657 | 0.0686 | 1/18 ≈ 0.0556 | 0.0100 | 0.0130 | **Sí** |

**Conclusión del Exp 2:** En ambos escenarios, la diferencia entre el promedio empírico y el valor teórico está dentro de 3 errores estándar, lo que confirma que la implementación del minimax y la simulación de los dados son correctas. El dragón no tiene empates (por regla), lo cual se refleja en la tabla.

## 5.3 Experimento 3: tres PNJ contra dos personas simuladas

Se enfrentaron tres tipos de PNJ (**minimax**, **voraz**, **azar**) contra dos tipos de personas simuladas (**azar**, **voraz**), con 1 000 partidas por combinación. Se reportan victorias, empates y derrotas desde la perspectiva del PNJ.

**La cripta del nigromante:**

| PNJ | Persona | Victorias PNJ | Empates | Derrotas PNJ | % Victorias | Promedio |
|---|---|---|---|---|---|---|
| **Minimax** | Azar | 697 | 90 | 213 | 69.7% | +0.484 |
| **Minimax** | Voraz | 529 | 61 | 410 | 52.9% | +0.119 |
| **Voraz** | Azar | 595 | 57 | 348 | 59.5% | +0.247 |
| **Voraz** | Voraz | 459 | 46 | 495 | 45.9% | -0.036 |
| **Azar** | Azar | 434 | 103 | 463 | 43.4% | -0.029 |
| **Azar** | Voraz | 292 | 65 | 643 | 29.2% | -0.351 |

**La guarida del dragón:**

| PNJ | Persona | Victorias PNJ | Empates | Derrotas PNJ | % Victorias | Promedio |
|---|---|---|---|---|---|---|
| **Minimax** | Azar | 859 | 0 | 141 | 85.9% | +0.718 |
| **Minimax** | Voraz | 821 | 0 | 179 | 82.1% | +0.642 |
| **Voraz** | Azar | 779 | 0 | 221 | 77.9% | +0.558 |
| **Voraz** | Voraz | 19 | 0 | 981 | 1.9% | -0.962 |
| **Azar** | Azar | 634 | 0 | 366 | 63.4% | +0.268 |
| **Azar** | Voraz | 155 | 0 | 845 | 15.5% | -0.690 |

**Análisis del Exp 3:**
*   **El minimax domina:** En ambos escenarios, el PNJ minimax es el que más gana, tanto contra la persona azar como contra la voraz. Esto demuestra que buscar hasta el final del árbol con minimax es superior a mirar solo el efecto inmediato (voraz) o elegir al azar.
*   **El caso atípico del Dragón (Voraz vs Voraz):** El guardián voraz solo gana el **1.9%** contra un pícaro voraz. Esto ocurre porque el pícaro voraz está diseñado para maximizar el tesoro robado de inmediato (recoger tesoros es siempre bueno), mientras que el guardián voraz, que solo mide la distancia al pícaro, toma decisiones subóptimas y no logra capturarlo antes de que el pícaro acumule los 3 puntos de tesoro. El minimax evita esto al anticipar las acciones del pícaro.
*   **El azar como PNJ es muy débil:** El PNJ azar pierde consistentemente contra una persona voraz (29.2% en cripta y 15.5% en dragón), ya que no aprovecha las oportunidades tácticas de capturar o atacar.

---

# 6. Conclusiones

1.  **Implementación correcta del algoritmo:** Los valores calculados a mano para el árbol de los dos últimos turnos (sección 4) coinciden exactamente con los valores impresos por el programa, lo que valida la lógica del minimax con decisiones aleatorias (expectiminimax) y el uso de probabilidades exactas (`Fraction`).
2.  **Comportamiento óptimo:** El PNJ minimax toma decisiones óptimas en los escenarios dados, maximizando su probabilidad de ganar en lugar de simplemente hacer el mayor daño posible. Esto se evidencia en la cripta, donde prefiere "Drenar vida" (que cura) sobre la "Maldición" (que hace más daño promedio), y en el dragón, donde anticipa que una red puede capturar al pícaro incluso si no está en la misma sala.
3.  **Ventaja teórica del PNJ:** En ambos escenarios, el valor del estado inicial desde la perspectiva del PNJ es ligeramente positivo (0.0264 en la cripta y 0.0556 en el dragón), lo que sugiere una pequeña ventaja estructural del PNJ, probablemente porque inicia con más PV en la cripta o porque el guardián tiene una condición de victoria más directa (capturar o ruido) en el dragón.
4.  **Superioridad del minimax frente a heurísticas simples:** Los resultados del experimento 3 demuestran que el minimax vence a los jugadores voraces y al azar en la gran mayoría de los casos. La búsqueda exhaustiva del árbol de juego (profundidad 6) y la evaluación precisa de los nodos de azar permiten al PNJ anticipar los resultados, algo que el jugador voraz no puede hacer.
5.  **Observación sobre el experimento 3 (Cripta vs Dragón):** En la cripta, el margen de victoria del minimax sobre la persona voraz (52.9%) es menor que en el dragón (82.1%). Esto puede deberse a que, en la cripta, el daño y las curaciones son más predecibles y el jugador voraz ya toma decisiones bastante buenas (hacer daño o curarse), mientras que en el dragón, el guardián minimax aprovecha mucho mejor las oportunidades de captura.