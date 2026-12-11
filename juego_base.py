"""
juego_base.py - Interfaz que debe cumplir cualquier escenario.

El minimax, los jugadores y los experimentos solo conocen esta interfaz, así que
funcionan igual con la Cripta, con el Dragón o con un escenario nuevo (el puente).

Convenciones:
  * El estado es inmutable (NamedTuple) y tiene el campo 'turno' = turnos ya jugados.
  * Turno par (0, 2, 4) juega la PERSONA; impar (1, 3, 5) juega el PNJ.
  * La utilidad se mide desde el punto de vista del PNJ: +1 gana, 0 empate, -1 pierde.
"""
from abc import ABC, abstractmethod
from fractions import Fraction
from typing import Any, List, Tuple

from reglas import PERSONA, PNJ, Accion, Resultado, fusionar

#clase abstracta base. No se puede instanciar directamente
#cada escenario hereda de aquí y sobreescribe los metodos abstractos 
class Juego(ABC):
    id = ""               # nombre corto para la línea de comandos
    nombre = ""           # nombre del escenario
    nombre_persona = ""   
    nombre_pnj = ""       

    @abstractmethod
    def estado_inicial(self) -> Any:
        ...                         #cuerpo vacio del método abstracto. Las clases hijas deben implementarlo

    #Este no es abstracto porque es igual en todos los escenarios
    def quien_juega(self, estado: Any) -> str:
        """Alternan los turnos y empieza la persona."""
        return PERSONA if estado.turno % 2 == 0 else PNJ        #turno par: juega la persona. turno impar: Juega el PNJ

    #lista de acciones que el jugador de turno puede elegir.
    #debe respetar el orden de desempate
    @abstractmethod
    def acciones_legales(self, estado: Any) -> List[Accion]:
        """Solo acciones que cumplen su condición, en el ORDEN de desempate."""

    @abstractmethod
    def resultados_crudos(self, estado: Any, accion: Accion) -> List[Resultado]:
        """Una rama por cada cara del dado (con probabilidad exacta)."""    #si la acción no usa dado, devuelve una sola rama con probabilidad 1

    def resultados(self, estado: Any, accion: Accion) -> List[Tuple[Any, Fraction]]:
        """Ramas del nodo de AZAR ya fusionadas: [(estado_hijo, probabilidad)]."""
        return fusionar(self.resultados_crudos(estado, accion))

    #devuelve True si la partida ya terminó
    @abstractmethod
    def es_terminal(self, estado: Any) -> bool:
        ...

    @abstractmethod
    def utilidad(self, estado: Any) -> int:
        """+1 gana el PNJ, 0 empate, -1 gana la persona (solo en estados terminales)."""

    @abstractmethod
    def motivo_final(self, estado: Any) -> str:
        """Texto que explica por qué terminó la partida."""

    # El minimax NUNCA usa esta función (busca hasta el final)
    @abstractmethod
    def valor_voraz(self, estado: Any, quien: str) -> float:
        """Qué tan bueno es 'estado' para 'quien', mirando solo lo inmediato.
        Lo usa únicamente el jugador voraz (experimento 3), nunca el minimax."""
