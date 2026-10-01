import os
import sys

from pathlib import Path

from dotenv import load_dotenv


def get_app_directory() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent

    return Path(__file__).resolve().parent


APP_DIRECTORY = get_app_directory()

load_dotenv(APP_DIRECTORY / ".env")


BACKEND_URL = os.getenv(
    "BACKEND_URL",
    "http://localhost:8000",
)

STATION_ID = os.getenv(
    "STATION_ID",
    "film-5",
)

AGENT_TOKEN = os.getenv(
    "AGENT_TOKEN",
    "",
)

BALANCE_MODE = os.getenv(
    "BALANCE_MODE",
    "simulation",
)

PRINTER_MODE = os.getenv(
    "PRINTER_MODE",
    "simulation",
)

PRINTER_NAME = os.getenv(
    "PRINTER_NAME",
    "",
)

BALANCE_PORT = os.getenv(
    "BALANCE_PORT",
    "",
)

BALANCE_BAUDRATE = os.getenv(
    "BALANCE_BAUDRATE",
    "",
)

BALANCE_BYTESIZE = os.getenv(
    "BALANCE_BYTESIZE",
    "",
)

BALANCE_PARITY = os.getenv(
    "BALANCE_PARITY",
    "",
)

BALANCE_STOPBITS = os.getenv(
    "BALANCE_STOPBITS",
    "",
)

BALANCE_TIMEOUT = os.getenv(
    "BALANCE_TIMEOUT",
    "1",
)

BALANCE_FORMAT = os.getenv(
    "BALANCE_FORMAT",
    "CONDEC",
)

BALANCE_TRANSMISSION_MODE = os.getenv(
    "BALANCE_TRANSMISSION_MODE",
    "continuous",
)