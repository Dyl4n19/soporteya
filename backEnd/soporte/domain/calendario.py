from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo


ZONA_SANTIAGO = ZoneInfo("America/Santiago")


def sumar_horas_habiles(inicio: datetime | None, horas: int, es_feriado) -> datetime | None:
    if inicio is None:
        return None
    actual = inicio.astimezone(ZONA_SANTIAGO)
    restantes = float(horas)
    while restantes > 0:
        if actual.weekday() < 5 and not es_feriado(actual.date()):
            manana = datetime.combine(actual.date() + timedelta(days=1), time.min, ZONA_SANTIAGO)
            disponibles = (manana.astimezone(timezone.utc) - actual.astimezone(timezone.utc)).total_seconds() / 3600
            if restantes <= disponibles:
                return (actual.astimezone(timezone.utc) + timedelta(hours=restantes)).astimezone(ZONA_SANTIAGO)
            restantes -= disponibles
        actual = datetime.combine(actual.date() + timedelta(days=1), time.min, ZONA_SANTIAGO)
    return actual


def horas_habiles_entre(inicio: datetime, fin: datetime, es_feriado) -> float:
    inicio_utc = inicio.astimezone(timezone.utc)
    fin_utc = fin.astimezone(timezone.utc)
    if fin_utc <= inicio_utc:
        return 0.0
    dia = inicio.astimezone(ZONA_SANTIAGO).date()
    ultimo = fin.astimezone(ZONA_SANTIAGO).date()
    total = 0.0
    while dia <= ultimo:
        if dia.weekday() < 5 and not es_feriado(dia):
            desde_dia = datetime.combine(dia, time.min, ZONA_SANTIAGO).astimezone(timezone.utc)
            hasta_dia = datetime.combine(dia + timedelta(days=1), time.min, ZONA_SANTIAGO).astimezone(timezone.utc)
            desde = max(inicio_utc, desde_dia)
            hasta = min(fin_utc, hasta_dia)
            total += max(0.0, (hasta - desde).total_seconds() / 3600)
        dia += timedelta(days=1)
    return total
