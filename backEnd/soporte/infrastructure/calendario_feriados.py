import json
import logging
import time
from datetime import date, datetime, timezone
from urllib.error import URLError
from urllib.request import Request, urlopen

from django.core.cache import caches


logger = logging.getLogger("soporteya.calendario")
URL_FERIADOS = "https://nagerholidays.com/api/v4/Holidays/CL/{year}"
VIGENCIA_CACHE_SEGUNDOS = 7 * 24 * 60 * 60
RETENCION_CACHE_SEGUNDOS = 365 * 24 * 60 * 60
NOMBRES_LOCALES = {
    "New Year's Day": "Año Nuevo",
    "Good Friday": "Viernes Santo",
    "Holy Saturday": "Sábado Santo",
    "Labour Day": "Día del Trabajo",
    "Labor Day": "Día del Trabajo",
    "Day of the Glories of the Navy": "Día de las Glorias Navales",
    "Indigenous Peoples' Day": "Día Nacional de los Pueblos Indígenas",
    "Saint Peter and Saint Paul": "San Pedro y San Pablo",
    "Our Lady of Mount Carmel": "Virgen del Carmen",
    "Assumption of Mary": "Asunción de la Virgen",
    "Independence Day": "Independencia Nacional",
    "Army Day": "Día de las Glorias del Ejército",
    "Day of the Races": "Encuentro de Dos Mundos",
    "Reformation Day": "Día de las Iglesias Evangélicas y Protestantes",
    "All Saints' Day": "Día de Todos los Santos",
    "Immaculate Conception": "Inmaculada Concepción",
    "Christmas Day": "Navidad",
}


class NagerDateCalendario:
    def __init__(self):
        self.cache = caches["feriados"]
        self.cache_local = {}

    def datos_anuales(self, year: int) -> dict:
        fresh_key = f"soporteya:feriados:cl:{year}:actual"
        stale_key = f"soporteya:feriados:cl:{year}:respaldo"
        fresh = self.cache.get(fresh_key)
        if fresh is not None:
            return {**fresh, "cacheado": True, "desactualizado": False, "disponible": True}

        try:
            request = Request(URL_FERIADOS.format(year=year), headers={"User-Agent": "SoporteYa/1.0"})
            with urlopen(request, timeout=3) as response:
                payload = json.load(response)
            if not isinstance(payload, list):
                raise ValueError("La respuesta de feriados no es una lista")
            holidays = sorted(
                ({"fecha": item["date"], "nombre": NOMBRES_LOCALES.get(item["name"], item["name"])}
                 for item in payload if item.get("nationalHoliday", True)),
                key=lambda item: item["fecha"],
            )
            data = {"feriados": holidays, "actualizado": datetime.now(timezone.utc).isoformat()}
            self.cache.set(fresh_key, data, VIGENCIA_CACHE_SEGUNDOS)
            self.cache.set(stale_key, data, RETENCION_CACHE_SEGUNDOS)
            return {**data, "cacheado": False, "desactualizado": False, "disponible": True}
        except (OSError, TimeoutError, URLError, ValueError, KeyError, json.JSONDecodeError) as error:
            logger.warning("No se pudo consultar Nager.Date para %s: %s", year, type(error).__name__)
            stale = self.cache.get(stale_key)
            if stale is not None:
                return {**stale, "cacheado": True, "desactualizado": True, "disponible": True}
            return {"feriados": [], "actualizado": None, "cacheado": False,
                    "desactualizado": False, "disponible": False}

    def es_feriado(self, dia: date) -> bool:
        now = time.monotonic()
        local = self.cache_local.get(dia.year)
        if local is None or local[0] <= now:
            data = self.datos_anuales(dia.year)
            days = {date.fromisoformat(item["fecha"]) for item in data["feriados"]}
            local = (now + 300, days)
            self.cache_local[dia.year] = local
        return dia in local[1]

    def proximos(self, desde: date, cantidad: int = 5) -> dict:
        yearly = [self.datos_anuales(year) for year in range(desde.year, desde.year + 2)]
        holidays = [item for data in yearly for item in data["feriados"] if item["fecha"] >= desde.isoformat()]
        holidays.sort(key=lambda item: item["fecha"])
        return {
            "pais": "Chile",
            "codigo_pais": "CL",
            "fuente": "Nager.Date",
            "feriados": holidays[:cantidad],
            "actualizado": next((data["actualizado"] for data in yearly if data["actualizado"]), None),
            "disponible": all(data["disponible"] for data in yearly),
            "usa_cache_antigua": any(data["desactualizado"] for data in yearly),
        }
