from datetime import date
from typing import Protocol


class CalendarioFeriadosPort(Protocol):
    def es_feriado(self, dia: date) -> bool: ...

    def proximos(self, desde: date, cantidad: int = 5) -> dict: ...
