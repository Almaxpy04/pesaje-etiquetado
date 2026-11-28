from pathlib import Path
from shutil import copy2
from datetime import datetime
from config import CATALOG_COLUMNS 

from openpyxl import load_workbook
import json
import sys

def get_app_directory() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent

    return Path(__file__).resolve().parents[2]


APP_DIRECTORY = get_app_directory()
DATA_DIRECTORY = APP_DIRECTORY / "data"
CURRENT_EXCEL_PATH = DATA_DIRECTORY / "current.xlsx"
TEMP_EXCEL_PATH = DATA_DIRECTORY / "temp.xlsx"
CURRENT_METADATA_PATH = DATA_DIRECTORY / "current.json"


def ensure_data_directory():
    DATA_DIRECTORY.mkdir(parents=True, exist_ok=True)


def read_current_excel():
    if not CURRENT_EXCEL_PATH.exists():
        raise FileNotFoundError("No existe un Excel activo")

    workbook = load_workbook(
        CURRENT_EXCEL_PATH,
        data_only=True,
    )

    worksheet = workbook.active

    rows = list(
        worksheet.iter_rows(
            values_only=True
        )
    )

    if not rows:
        return {
            "columns": [],
            "rows": [],
        }

    columns = [
        str(value).strip()
        if value is not None
        else ""
        for value in rows[0]
    ]

    data_rows = []

    for row in rows[1:]:
        data_rows.append(
            dict(zip(columns, row))
        )

    return {
        "columns": columns,
        "rows": data_rows,
    }


def save_current_excel(source_path: str):
    ensure_data_directory()

    source = Path(source_path)

    if source.suffix.lower() != ".xlsx":
        raise ValueError("El archivo debe ser .xlsx")

    copy2(source, TEMP_EXCEL_PATH)

    try:
        workbook = load_workbook(
            TEMP_EXCEL_PATH,
            read_only=True,
            data_only=True,
        )

        workbook.close()

    except Exception as error:
        if TEMP_EXCEL_PATH.exists():
            TEMP_EXCEL_PATH.unlink()

        raise ValueError(
            "No se pudo leer el archivo Excel"
        ) from error

    TEMP_EXCEL_PATH.replace(CURRENT_EXCEL_PATH)

    metadata = {
        "original_name": source.name,
        "updated_at": datetime.now().isoformat(
            timespec="seconds"
        ),
    }

    CURRENT_METADATA_PATH.write_text(
        json.dumps(
            metadata,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

def get_current_excel_info():
    if not CURRENT_EXCEL_PATH.exists():
        return None

    if not CURRENT_METADATA_PATH.exists():
        return {
            "original_name": CURRENT_EXCEL_PATH.name,
            "updated_at": None,
        }

    return json.loads(
        CURRENT_METADATA_PATH.read_text(
            encoding="utf-8"
        )
    )  

def get_columns() -> list[str]:
    excel = read_current_excel()

    return excel["columns"] 

def get_products() -> list[str]:
    return get_unique_values("producto")

def get_clients() -> list[str]:
    return get_unique_values("cliente")


def get_machines() -> list[str]:
    return get_unique_values("maquina")    

def get_unique_values(
    column_key: str,
) -> list[str]:
    excel = read_current_excel()

    column_name = CATALOG_COLUMNS[column_key]

    if column_name not in excel["columns"]:
        raise ValueError(
            f"No existe la columna requerida: {column_name}"
        )

    values = []

    for row in excel["rows"]:
        value = row.get(column_name)

        if value is None:
            continue

        value = str(value).strip()

        if not value:
            continue

        values.append(value)

    return sorted(set(values))

def get_codes() -> list[str]:
    return get_unique_values("codigo")    

def get_product_by_code(code: str) -> str | None:
    excel = read_current_excel()

    code_column = CATALOG_COLUMNS["codigo"]
    product_column = CATALOG_COLUMNS["producto"]

    if code_column not in excel["columns"]:
        raise ValueError(
            f"No existe la columna requerida: {code_column}"
        )

    if product_column not in excel["columns"]:
        raise ValueError(
            f"No existe la columna requerida: {product_column}"
        )

    target_code = code.strip()

    for row in excel["rows"]:
        row_code = row.get(code_column)

        if row_code is None:
            continue

        if str(row_code).strip() != target_code:
            continue

        product = row.get(product_column)

        if product is None:
            return None

        return str(product).strip()

    return None


def get_code_by_product(product: str) -> str | None:
    excel = read_current_excel()

    product_column = CATALOG_COLUMNS["producto"]
    code_column = CATALOG_COLUMNS["codigo"]

    if product_column not in excel["columns"]:
        raise ValueError(
            f"No existe la columna requerida: {product_column}"
        )

    if code_column not in excel["columns"]:
        raise ValueError(
            f"No existe la columna requerida: {code_column}"
        )

    target_product = product.strip()

    for row in excel["rows"]:
        row_product = row.get(product_column)

        if row_product is None:
            continue

        if str(row_product).strip() != target_product:
            continue

        code = row.get(code_column)

        if code is None:
            return None

        return str(code).strip()

    return None
