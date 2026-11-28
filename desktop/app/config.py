import configparser
import sys
from pathlib import Path


def get_app_directory() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent

    return Path(__file__).resolve().parents[1]


APP_DIRECTORY = get_app_directory()
CONFIG_PATH = APP_DIRECTORY / "config.ini"


config = configparser.ConfigParser()

if not CONFIG_PATH.exists():
    raise FileNotFoundError(
        f"No se encontró el archivo de configuración: {CONFIG_PATH}"
    )

config.read(
    CONFIG_PATH,
    encoding="utf-8",
)


# -------------------------
# Balanza
# -------------------------

BALANCE_MODE = config.get(
    "balance",
    "mode",
    fallback="simulation",
)

BALANCE_PORT = config.get(
    "balance",
    "port",
    fallback="COM1",
)

BALANCE_BAUDRATE = config.get(
    "balance",
    "baudrate",
    fallback="9600",
)

BALANCE_BYTESIZE = config.get(
    "balance",
    "bytesize",
    fallback="8",
)

BALANCE_PARITY = config.get(
    "balance",
    "parity",
    fallback="N",
)

BALANCE_STOPBITS = config.get(
    "balance",
    "stopbits",
    fallback="1",
)

BALANCE_TIMEOUT = config.get(
    "balance",
    "timeout",
    fallback="1",
)

BALANCE_DIAGNOSTIC_BAUDRATES = config.get(
    "balance", "diagnostic_baudrates", fallback="9600,4800,2400,1200,19200",
)

BALANCE_DIAGNOSTIC_SECONDS = config.getfloat(
    "balance", "diagnostic_seconds", fallback=5.0,
)


def get_balance_diagnostic_settings() -> dict:
    """Carga solo al diagnosticar; admite archivos anteriores sin la nueva sección."""
    defaults = {
        "ports": BALANCE_PORT,
        "baudrates": BALANCE_DIAGNOSTIC_BAUDRATES,
        "bytesizes": "8",
        "parities": "N",
        "stopbits": "1",
        "seconds_per_test": str(BALANCE_DIAGNOSTIC_SECONDS),
    }
    return {
        key: config.get("balance_diagnostic", key, fallback=value)
        for key, value in defaults.items()
    }


# -------------------------
# Impresora
# -------------------------

PRINTER_MODE = config.get(
    "printer",
    "mode",
    fallback="simulation",
)

PRINTER_NAME = config.get(
    "printer",
    "name",
    fallback="TSC TTP-2410MT",
)


# -------------------------
# Fecha productiva
# -------------------------

PRODUCTION_DAY_START = config.get(
    "production",
    "day_start",
    fallback="06:00",
)


# -------------------------
# Excel provisional
# -------------------------

CATALOG_COLUMNS = {
    "producto": "Producto",
    "codigo": "Codigo",
    "cliente": "Cliente",
    "maquina": "Maquina",
}
