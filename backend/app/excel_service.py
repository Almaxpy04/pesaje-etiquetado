import json
import shutil

from datetime import datetime
from pathlib import Path

import pandas as pd
from fastapi import UploadFile


DATA_DIR = Path("data")
CURRENT_EXCEL = DATA_DIR / "current.xlsx"
CURRENT_METADATA = DATA_DIR / "current.json"
TEMP_EXCEL = DATA_DIR / "temp.xlsx"


def get_current_excel_info():
    if not CURRENT_EXCEL.exists() or not CURRENT_METADATA.exists():
        return None

    with CURRENT_METADATA.open("r", encoding="utf-8") as file:
        metadata = json.load(file)

    return metadata


def save_current_excel(file: UploadFile):
    DATA_DIR.mkdir(exist_ok=True)

    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise ValueError("INVALID_EXTENSION")

    try:
        with TEMP_EXCEL.open("wb") as temp_file:
            shutil.copyfileobj(file.file, temp_file)

        pd.read_excel(TEMP_EXCEL)

        TEMP_EXCEL.replace(CURRENT_EXCEL)

        metadata = {
            "original_name": file.filename,
            "uploaded_at": datetime.now().isoformat(timespec="seconds"),
        }

        with CURRENT_METADATA.open("w", encoding="utf-8") as metadata_file:
            json.dump(
                metadata,
                metadata_file,
                ensure_ascii=False,
                indent=2,
            )

        return metadata

    except Exception:
        if TEMP_EXCEL.exists():
            TEMP_EXCEL.unlink()

        raise

def get_clients():
    if not CURRENT_EXCEL.exists():
        return []

    dataframe = pd.read_excel(CURRENT_EXCEL)

    if "Cliente" not in dataframe.columns:
        raise ValueError("CLIENT_COLUMN_NOT_FOUND")

    clients = (
        dataframe["Cliente"]
        .dropna()
        .astype(str)
        .str.strip()
    )

    clients = clients[clients != ""]

    return sorted(clients.unique().tolist())

def get_products_by_client(client: str):
    if not CURRENT_EXCEL.exists():
        return []

    dataframe = pd.read_excel(CURRENT_EXCEL)

    required_columns = {"Cliente", "Producto"}

    if not required_columns.issubset(dataframe.columns):
        raise ValueError("PRODUCT_COLUMNS_NOT_FOUND")

    filtered = dataframe[
        dataframe["Cliente"].astype(str).str.strip() == client.strip()
    ]

    products = (
        filtered["Producto"]
        .dropna()
        .astype(str)
        .str.strip()
    )

    products = products[products != ""]

    return sorted(products.unique().tolist())

def get_ops_by_client_and_product(client: str, product: str):
    if not CURRENT_EXCEL.exists():
        return []

    dataframe = pd.read_excel(CURRENT_EXCEL)

    required_columns = {"Cliente", "Producto", "OP_Nro"}

    if not required_columns.issubset(dataframe.columns):
        raise ValueError("OP_COLUMNS_NOT_FOUND")

    filtered = dataframe[
        (
            dataframe["Cliente"]
            .astype(str)
            .str.strip()
            == client.strip()
        )
        &
        (
            dataframe["Producto"]
            .astype(str)
            .str.strip()
            == product.strip()
        )
    ]

    ops = (
        filtered["OP_Nro"]
        .dropna()
        .astype(str)
        .str.strip()
    )

    ops = ops[ops != ""]

    return sorted(ops.unique().tolist())

def get_row_by_selection(
    client: str,
    product: str,
    op_nro: str,
):
    if not CURRENT_EXCEL.exists():
        return None

    dataframe = pd.read_excel(CURRENT_EXCEL)

    required_columns = {
        "Cliente",
        "Producto",
        "OP_Nro",
        "Cantidad",
        "Maquina",
        "Codigo",
        "Lote",
        "Nro_Paq_Bob",
    }

    if not required_columns.issubset(dataframe.columns):
        raise ValueError("DETAIL_COLUMNS_NOT_FOUND")

    filtered = dataframe[
        (
            dataframe["Cliente"]
            .astype(str)
            .str.strip()
            == client.strip()
        )
        &
        (
            dataframe["Producto"]
            .astype(str)
            .str.strip()
            == product.strip()
        )
        &
        (
            dataframe["OP_Nro"]
            .astype(str)
            .str.strip()
            == op_nro.strip()
        )
    ]

    if filtered.empty:
        return None

    row = filtered.iloc[0]

    return {
        "cantidad": str(row["Cantidad"]),
        "maquina": str(row["Maquina"]),
        "codigo": str(row["Codigo"]),
        "lote": str(row["Lote"]),
        "nro_paquete_bobina": str(row["Nro_Paq_Bob"]),
    }