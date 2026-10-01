from abc import ABC, abstractmethod

from tspl import build_tspl


class LabelPrinter(ABC):
    @abstractmethod
    def print_label(self, label_data: dict) -> None:
        pass


class SimulationLabelPrinter(LabelPrinter):
    def print_label(self, label_data: dict) -> None:
        tspl = build_tspl(label_data)

        print()
        print("IMPRESIÓN SIMULADA - TSPL")
        print("--------------------------------")
        print(tspl)
        print("--------------------------------")
        print()

class WindowsLabelPrinter(LabelPrinter):
    def __init__(self, printer_name: str):
        if not printer_name:
            raise ValueError(
                "PRINTER_NAME no está configurado"
            )

        self.printer_name = printer_name

    def print_label(self, label_data: dict) -> None:
        tspl = build_tspl(label_data)

        print()
        print(
            f"Impresión Windows preparada para: "
            f"{self.printer_name}"
        )
        print("TSPL generado correctamente.")
        print()

        # En el siguiente paso de integración real,
        # este TSPL será enviado a Windows como impresión RAW.


def create_label_printer(
    mode: str,
    printer_name: str = "",
) -> LabelPrinter:
    if mode == "simulation":
        return SimulationLabelPrinter()

    if mode == "windows":
        return WindowsLabelPrinter(printer_name)

    raise ValueError(
        f"Modo de impresora no soportado: {mode}"
    )