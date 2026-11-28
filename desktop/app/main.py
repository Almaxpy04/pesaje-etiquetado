import logging
import sys
import argparse

from PyQt5.QtWidgets import QApplication

from logging_config import configure_logging
from ui.main_window import MainWindow


def main():
    configure_logging()

    if any(arg == "--diagnostico" or arg.startswith("--diagnostico=") for arg in sys.argv[1:]):
        parser = argparse.ArgumentParser(description="Diagnóstico de hardware")
        parser.add_argument("--diagnostico", choices=("impresora", "balanza"), required=True)
        arguments = parser.parse_args()
        from diagnostics import run_diagnostic
        sys.exit(run_diagnostic(arguments.diagnostico))

    logger = logging.getLogger(__name__)

    logger.info(
        "Aplicación iniciada"
    )

    app = QApplication(sys.argv)

    window = MainWindow()
    window.show()

    exit_code = app.exec_()

    logger.info(
        "Aplicación finalizada"
    )

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
