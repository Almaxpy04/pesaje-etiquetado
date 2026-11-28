from abc import ABC, abstractmethod

import win32print

from label.tspl import build_diagnostic_tspl, build_tspl

import logging

logger = logging.getLogger(__name__)

class LabelPrinter(ABC):

    @abstractmethod
    def print_label(self, label_data: dict) -> None:
        pass


class SimulationLabelPrinter(LabelPrinter):

    def diagnose(self) -> None:
        tspl = build_diagnostic_tspl()
        logger.info("DIAGNOSTICO IMPRESORA SIMULADO: %s bytes TSPL; %r",
                    len(tspl.encode("cp1252")), tspl)

    def print_label(self, label_data: dict) -> None:

        logger.info(
            "Impresión simulada iniciada"
        )
        tspl = build_tspl(label_data)

        print("=== TSPL SIMULADO ===")
        print(tspl)
        print("=====================")


class TSCWindowsPrinter(LabelPrinter):

    def __init__(self, printer_name: str):
        if not printer_name:
            raise ValueError(
                "El nombre de la impresora no está configurado"
            )

        self.printer_name = printer_name

    def print_label(self, label_data: dict) -> None:
        tspl = build_tspl(label_data)
        self._send_raw(tspl, "Etiqueta de producción")

    def diagnose(self) -> None:
        self._send_raw(build_diagnostic_tspl(), "Diagnóstico de impresora")

    def _send_raw(self, tspl: str, document_name: str) -> None:

        printer = None

        try:
            payload = tspl.encode("cp1252", errors="replace")
            logger.info("Impresora exacta: %r | Bytes TSPL preparados: %s",
                        self.printer_name, len(payload))
            logger.info(
                "Intentando imprimir en: %s",
                self.printer_name,
            )

            printer = win32print.OpenPrinter(
                self.printer_name
            )

            job_id = win32print.StartDocPrinter(
                printer,
                1,
                (
                    document_name,
                    None,
                    "RAW",
                ),
            )

            if not job_id:
                raise OSError("Windows no aceptó el trabajo RAW")
            logger.info("Windows acepta el trabajo RAW: job_id=%s", job_id)

            try:
                win32print.StartPagePrinter(
                    printer
                )

                written = win32print.WritePrinter(
                    printer,
                    payload,
                )
                logger.info("WritePrinter retornó: %r | Bytes preparados: %s",
                            written, len(payload))
                if written != len(payload):
                    raise OSError(f"Escritura RAW incompleta: {written}/{len(payload)} bytes")

                win32print.EndPagePrinter(
                    printer
                )

            finally:
                win32print.EndDocPrinter(
                    printer
                )

            logger.info(
                "Trabajo RAW enviado a: %s (aceptación del spooler; impresión física no confirmada)",
                self.printer_name,
            )

        except Exception:
            logger.exception(
                "Error imprimiendo en: %s",
                self.printer_name,
            )
            raise

        finally:
            if printer is not None:
                try:
                    win32print.ClosePrinter(printer)
                except Exception:
                    logger.exception("Error cerrando impresora: %r", self.printer_name)


def create_label_printer(
    mode: str,
    printer_name: str = "",
) -> LabelPrinter:

    if mode == "simulation":
        return SimulationLabelPrinter()

    if mode == "windows":
        return TSCWindowsPrinter(
            printer_name=printer_name
        )

    raise ValueError(
        f"Modo de impresora no soportado: {mode}"
    )
