"""Pruebas explícitas de hardware, sin UI, Excel ni parsing de peso."""
import logging

import config
from services.balance import create_balance_reader, diagnose_serial
from services.printer import create_label_printer

logger = logging.getLogger(__name__)


def run_diagnostic(device: str) -> int:
    balance = None
    try:
        if device == "impresora":
            logger.info("DIAGNOSTICO IMPRESORA INICIADO | modo=%s | nombre=%r",
                        config.PRINTER_MODE, config.PRINTER_NAME)
            create_label_printer(config.PRINTER_MODE, config.PRINTER_NAME).diagnose()
        elif device == "balanza":
            logger.info("DIAGNOSTICO BALANZA SOLICITADO | modo=%s", config.BALANCE_MODE)
            if config.BALANCE_MODE == "serial":
                results = diagnose_serial(
                    **config.get_balance_diagnostic_settings(),
                    timeout=config.BALANCE_TIMEOUT,
                )
                return 1 if any(result["error"] for result in results.values()) else 0
            balance = create_balance_reader(
                mode=config.BALANCE_MODE, port=config.BALANCE_PORT,
                baudrate=config.BALANCE_BAUDRATE, bytesize=config.BALANCE_BYTESIZE,
                parity=config.BALANCE_PARITY, stopbits=config.BALANCE_STOPBITS,
                timeout=config.BALANCE_TIMEOUT,
            )
            balance.diagnose(config.BALANCE_DIAGNOSTIC_SECONDS)
        else:
            raise ValueError(f"Diagnóstico desconocido: {device}")
        return 0
    except Exception:
        logger.exception("Diagnóstico fallido: %s", device)
        return 1
    finally:
        if balance is not None and hasattr(balance, "connection"):
            try:
                balance.connection.close()
                logger.info("Puerto de diagnóstico cerrado")
            except Exception:
                logger.exception("Error cerrando puerto de diagnóstico")
                return 1
