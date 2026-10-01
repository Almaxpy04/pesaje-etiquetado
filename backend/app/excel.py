from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, Query
from app.auth import require_auth
from app.excel_service import (
    get_current_excel_info,
    get_clients,
    get_products_by_client,
    save_current_excel,
    get_ops_by_client_and_product,
    get_row_by_selection,
)


router = APIRouter(prefix="/excel", tags=["excel"])

@router.get("/current")
def get_current_excel(
    username: str = Depends(require_auth),
):
    info = get_current_excel_info()

    if info is None:
        return {
            "active": False,
            "file": None,
        }

    return {
        "active": True,
        "file": info,
    }

@router.post("/upload")
def upload_excel(
    file: UploadFile = File(...),
    username: str = Depends(require_auth),
):
    try:
        metadata = save_current_excel(file)

        return {
            "message": "Excel cargado correctamente",
            "file": metadata,
        }

    except ValueError as error:
        if str(error) == "INVALID_EXTENSION":
            raise HTTPException(
                status_code=400,
                detail="El archivo debe tener formato .xlsx",
            )

        raise HTTPException(
            status_code=400,
            detail="No se pudo leer el archivo Excel",
        )

@router.get("/clients")
def get_excel_clients(
    username: str = Depends(require_auth),
):
    try:
        clients = get_clients()

        return {
            "clients": clients,
        }

    except ValueError as error:
        if str(error) == "CLIENT_COLUMN_NOT_FOUND":
            raise HTTPException(
                status_code=400,
                detail="El Excel no contiene la columna Cliente",
            )

        raise HTTPException(
            status_code=400,
            detail="No se pudieron leer los clientes del Excel",
        )

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="No se pudieron leer los clientes del Excel",
        )    

@router.get("/products")
def get_excel_products(
    cliente: str = Query(...),
    username: str = Depends(require_auth),
):
    try:
        products = get_products_by_client(cliente)

        return {
            "products": products,
        }

    except ValueError as error:
        if str(error) == "PRODUCT_COLUMNS_NOT_FOUND":
            raise HTTPException(
                status_code=400,
                detail="El Excel no contiene las columnas Cliente y Producto",
            )

        raise HTTPException(
            status_code=400,
            detail="No se pudieron leer los productos del Excel",
        )

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="No se pudieron leer los productos del Excel",
        )

@router.get("/ops")
def get_excel_ops(
    cliente: str = Query(...),
    producto: str = Query(...),
    username: str = Depends(require_auth),
):
    try:
        ops = get_ops_by_client_and_product(
            cliente,
            producto,
        )

        return {
            "ops": ops,
        }

    except ValueError as error:
        if str(error) == "OP_COLUMNS_NOT_FOUND":
            raise HTTPException(
                status_code=400,
                detail=(
                    "El Excel no contiene las columnas "
                    "Cliente, Producto y OP_Nro"
                ),
            )

        raise HTTPException(
            status_code=400,
            detail="No se pudieron leer las OP del Excel",
        )

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="No se pudieron leer las OP del Excel",
        )

@router.get("/row")
def get_excel_row(
    cliente: str = Query(...),
    producto: str = Query(...),
    op_nro: str = Query(...),
    username: str = Depends(require_auth),
):
    try:
        row = get_row_by_selection(
            cliente,
            producto,
            op_nro,
        )

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="No se encontró la selección en el Excel",
            )

        return {
            "data": row,
        }

    except HTTPException:
        raise

    except ValueError as error:
        if str(error) == "DETAIL_COLUMNS_NOT_FOUND":
            raise HTTPException(
                status_code=400,
                detail=(
                    "El Excel no contiene todas las columnas "
                    "necesarias para completar los datos"
                ),
            )

        raise HTTPException(
            status_code=400,
            detail="No se pudieron leer los datos del Excel",
        )

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="No se pudieron leer los datos del Excel",
        )