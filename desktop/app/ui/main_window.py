from PyQt5.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

import logging

from services.excel_service import (
    get_clients,
    get_code_by_product,
    get_codes,
    get_current_excel_info,
    get_machines,
    get_product_by_code,
    get_products,
    save_current_excel,
)
from services.production_date_service import get_production_date

from config import (
    BALANCE_BAUDRATE,
    BALANCE_BYTESIZE,
    BALANCE_MODE,
    BALANCE_PARITY,
    BALANCE_PORT,
    BALANCE_STOPBITS,
    BALANCE_TIMEOUT,
    PRINTER_MODE,
    PRINTER_NAME,
)

from services.balance import create_balance_reader
from services.printer import create_label_printer

logger = logging.getLogger(__name__)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Sistema de Pesaje y Etiquetado")
        self.resize(1100, 800)
        self.setMinimumSize(850, 650)

        self.setStyleSheet(
            """
            QMainWindow {
                background-color: #f4f6f8;
            }

            QLabel {
                color: #1f2937;
                font-size: 14px;
            }

            QGroupBox {
                background-color: white;
                border: 1px solid #d1d5db;
                border-radius: 10px;
                margin-top: 12px;
                padding: 15px;
                font-size: 15px;
                font-weight: 600;
                color: #111827;
            }

            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 6px;
            }

            QComboBox,
            QLineEdit {
                min-height: 36px;
                padding: 6px 10px;
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                background-color: white;
                font-size: 14px;
            }

            QComboBox:focus,
            QLineEdit:focus {
                border: 1px solid #2563eb;
            }

            QPushButton {
                min-height: 36px;
                padding: 8px 16px;
                border-radius: 6px;
                border: none;
                background-color: #2563eb;
                color: white;
                font-weight: 600;
            }

            QPushButton:hover {
                background-color: #1d4ed8;
            }

            QPushButton:pressed {
                background-color: #1e40af;
            }

            QPushButton:disabled {
                background-color: #cbd5e1;
                color: #64748b;
            }
            """
        )

        # -------------------------------------------------
        # Servicios
        # -------------------------------------------------

        self.balance = create_balance_reader(
            mode=BALANCE_MODE,
            port=BALANCE_PORT,
            baudrate=BALANCE_BAUDRATE,
            bytesize=BALANCE_BYTESIZE,
            parity=BALANCE_PARITY,
            stopbits=BALANCE_STOPBITS,
            timeout=BALANCE_TIMEOUT,
        )

        logger.info(
            "Balanza configurada - modo=%s puerto=%s baudrate=%s %s%s%s",
            BALANCE_MODE,
            BALANCE_PORT,
            BALANCE_BAUDRATE,
            BALANCE_BYTESIZE,
            BALANCE_PARITY,
            BALANCE_STOPBITS,
        )

        self.printer = create_label_printer(
            mode=PRINTER_MODE,
            printer_name=PRINTER_NAME,
        )

        logger.info(
            "Impresora configurada - modo=%s nombre=%s",
            PRINTER_MODE,
            PRINTER_NAME,
        )

        # -------------------------------------------------
        # Widgets - Archivo de datos
        # -------------------------------------------------

        self.excel_name_label = QLabel()
        self.excel_date_label = QLabel()

        self.change_excel_button = QPushButton("Cambiar Excel")
        self.change_excel_button.clicked.connect(
            self.handle_change_excel
        )

        # -------------------------------------------------
        # Widgets - Datos de producción
        # -------------------------------------------------

        self.code_combo = QComboBox()
        self.code_combo.addItem("Seleccione un código")

        self.code_combo.currentTextChanged.connect(
            self.handle_code_change
        )        

        self.product_combo = QComboBox()
        self.product_combo.addItem("Seleccione un producto")

        self.product_combo.currentTextChanged.connect(
                    self.handle_product_change
    )

        self.client_combo = QComboBox()
        self.client_combo.addItem("Seleccione un cliente")

        self.machine_combo = QComboBox()
        self.machine_combo.addItem("Seleccione una máquina")

        self.ope_input = QLineEdit()
        self.ope_input.setPlaceholderText("Ingrese la OPE")

        self.operator_combo = QComboBox()
        self.operator_combo.addItem("Pendiente de Excel real")
        self.operator_combo.setEnabled(False)

        self.shift_combo = QComboBox()
        self.shift_combo.addItem("Pendiente de Excel real")
        self.shift_combo.setEnabled(False)

        self.production_date_value = QLabel()

        # -------------------------------------------------
        # Widgets - Peso
        # -------------------------------------------------

        self.weight_value = QLabel("--.-- kg")
        self.weight_value.setStyleSheet(
            """
            font-size: 36px;
            font-weight: 700;
            color: #111827;
            """
        )

        self.balance_status_label = QLabel("Estado: Sin lectura")
        self.balance_status_label.setStyleSheet(
            """
            font-size: 13px;
            color: #64748b;
            """
        )

        self.read_weight_button = QPushButton("Leer peso")
        self.read_weight_button.clicked.connect(
            self.handle_read_weight
        )

        self.last_weight_result = None

        # -------------------------------------------------
        # Widgets - Impresión
        # -------------------------------------------------

        self.print_button = QPushButton("Imprimir etiqueta")
        self.print_button.setMinimumHeight(50)
        self.print_button.clicked.connect(
            self.handle_print
        )

        # -------------------------------------------------
        # Layout principal
        # -------------------------------------------------

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(30, 25, 30, 25)
        main_layout.setSpacing(20)

        title = QLabel("Sistema de Pesaje y Etiquetado")
        title.setStyleSheet(
            """
            font-size: 26px;
            font-weight: 700;
            color: #111827;
            margin-bottom: 10px;
            """
        )
        main_layout.addWidget(title)

        # -------------------------------------------------
        # 1. Archivo de datos
        # -------------------------------------------------

        excel_group = QGroupBox("Archivo de datos")
        excel_layout = QVBoxLayout()

        excel_layout.addWidget(self.excel_name_label)
        excel_layout.addWidget(self.excel_date_label)

        excel_button_layout = QHBoxLayout()
        excel_button_layout.addStretch()
        excel_button_layout.addWidget(self.change_excel_button)

        excel_layout.addLayout(excel_button_layout)
        excel_group.setLayout(excel_layout)

        main_layout.addWidget(excel_group)

        # -------------------------------------------------
        # 2. Datos de producción
        # -------------------------------------------------

        production_group = QGroupBox("Datos de producción")

        production_layout = QFormLayout()
        production_layout.setHorizontalSpacing(25)
        production_layout.setVerticalSpacing(15)

        production_layout.addRow(
            "Código:",
            self.code_combo,
        )

        production_layout.addRow(
            "Producto:",
            self.product_combo,
        )

        production_layout.addRow(
            "Cliente:",
            self.client_combo,
        )

        production_layout.addRow(
            "Máquina:",
            self.machine_combo,
        )

        production_layout.addRow(
            "OPE:",
            self.ope_input,
        )

        production_layout.addRow(
            "Operario:",
            self.operator_combo,
        )

        production_layout.addRow(
            "Turno:",
            self.shift_combo,
        )

        production_layout.addRow(
            "Fecha de producción:",
            self.production_date_value,
        )

        production_group.setLayout(production_layout)

        main_layout.addWidget(production_group)

        # -------------------------------------------------
        # 3. Peso
        # -------------------------------------------------

        weight_group = QGroupBox("Peso")
        weight_layout = QVBoxLayout()

        weight_layout.addWidget(self.weight_value)
        weight_layout.addWidget(self.balance_status_label)
        weight_layout.addWidget(self.read_weight_button)

        weight_group.setLayout(weight_layout)

        main_layout.addWidget(weight_group)

        # -------------------------------------------------
        # 4. Imprimir etiqueta
        # -------------------------------------------------

        main_layout.addWidget(self.print_button)

        main_layout.addStretch()

        # -------------------------------------------------
        # Contenedor con scroll
        # -------------------------------------------------

        content_widget = QWidget()
        content_widget.setLayout(main_layout)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QScrollArea.NoFrame)
        scroll_area.setWidget(content_widget)

        self.setCentralWidget(scroll_area)

        # -------------------------------------------------
        # Carga inicial
        # -------------------------------------------------

        self.load_excel_info()
        self.load_products()
        self.load_clients()
        self.load_machines()
        self.load_production_date()
        self.load_codes()

    def load_excel_info(self):
        info = get_current_excel_info()

        if info is None:
            self.excel_name_label.setText(
                "Excel activo: Ninguno"
            )
            self.excel_date_label.setText(
                "Actualizado: --"
            )
            return

        self.excel_name_label.setText(
            f"Excel activo: {info['original_name']}"
        )

        self.excel_date_label.setText(
            f"Actualizado: {info['updated_at'] or '--'}"
        )

    def handle_change_excel(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar Excel",
            "",
            "Archivos Excel (*.xlsx)",
        )

        if not file_path:
            return

        try:
            save_current_excel(file_path)

        except ValueError as error:
            QMessageBox.warning(
                self,
                "Excel inválido",
                str(error),
            )
            return

        except Exception:
            QMessageBox.critical(
                self,
                "Error",
                "No se pudo cargar el archivo Excel.",
            )
            return

        self.load_excel_info()
        self.load_products()
        self.load_clients()
        self.load_machines()
        self.load_codes()

        QMessageBox.information(
            self,
            "Excel actualizado",
            "El archivo Excel fue cargado correctamente.",
        )

    def load_products(self):
        self.product_combo.clear()
        self.product_combo.addItem(
            "Seleccione un producto"
        )

        try:
            products = get_products()
            self.product_combo.addItems(products)

        except Exception:
            QMessageBox.warning(
                self,
                "Productos",
                "No se pudieron cargar los productos del Excel activo.",
            )

    def load_clients(self):
        self.client_combo.clear()
        self.client_combo.addItem(
            "Seleccione un cliente"
        )

        try:
            self.client_combo.addItems(
                get_clients()
            )

        except Exception:
            QMessageBox.warning(
                self,
                "Clientes",
                "No se pudieron cargar los clientes del Excel activo.",
            )

    def load_machines(self):
        self.machine_combo.clear()
        self.machine_combo.addItem(
            "Seleccione una máquina"
        )

        try:
            self.machine_combo.addItems(
                get_machines()
            )

        except Exception:
            QMessageBox.warning(
                self,
                "Máquinas",
                "No se pudieron cargar las máquinas del Excel activo.",
            )

    def load_production_date(self):
        production_date = get_production_date()

        self.production_date_value.setText(
            production_date.strftime("%d/%m/%Y")
        )

    def handle_read_weight(self):
        try:
            result = self.balance.read_weight()
            self.last_weight_result = result

            if not result["connected"]:
                self.balance_status_label.setText(
                    "Estado: Balanza desconectada"
                )

                QMessageBox.warning(
                    self,
                    "Balanza",
                    "La balanza no está conectada.",
                )
                return

            weight = result["weight"]

            self.weight_value.setText(
                f"{weight:.2f} kg"
            )

            if result["stable"]:
                self.balance_status_label.setText(
                    "Estado: Peso estable"
                )
            else:
                self.balance_status_label.setText(
                    "Estado: Peso inestable"
                )

        except Exception:

            self.last_weight_result = None

            self.balance_status_label.setText(
                "Estado: Error de lectura"
            )

            QMessageBox.critical(
                self,
                "Balanza",
                "No se pudo obtener el peso.",
            )

    def validate_print_data(self) -> str | None:
        if self.code_combo.currentIndex() == 0:
            return "Debe seleccionar un código."

        if self.product_combo.currentIndex() == 0:
            return "Debe seleccionar un producto."

        if self.client_combo.currentIndex() == 0:
            return "Debe seleccionar un cliente."

        if self.machine_combo.currentIndex() == 0:
            return "Debe seleccionar una máquina."

        if not self.ope_input.text().strip():
            return "Debe ingresar la OPE."

        if self.last_weight_result is None:
            return "Debe leer el peso antes de imprimir."

        if not self.last_weight_result["connected"]:
            return "La balanza no está conectada."

        if not self.last_weight_result["stable"]:
            return "El peso no está estable."

        if self.last_weight_result["weight"] <= 0:
            return "El peso debe ser mayor a 0."

        return None
    
    def handle_print(self):

        error = self.validate_print_data()

        if error:
            QMessageBox.warning(
                self,
                "Datos incompletos",
                error,
            )
            return
        
        label_data = {
            "producto": self.product_combo.currentText(),
            "cliente": self.client_combo.currentText(),
            "maquina": self.machine_combo.currentText(),
            "ope": self.ope_input.text().strip(),
            "operario": self.operator_combo.currentText(),
            "turno": self.shift_combo.currentText(),
            "fecha_produccion": self.production_date_value.text(),
            "peso": self.weight_value.text(),
        }

        try:
            self.printer.print_label(
                label_data
            )

            QMessageBox.information(
                self,
                "Impresión",
                "Etiqueta enviada correctamente.",
            )

        except Exception:
            QMessageBox.critical(
                self,
                "Impresión",
                "No se pudo imprimir la etiqueta.",
            )
    def load_codes(self):
        self.code_combo.clear()
        self.code_combo.addItem("Seleccione un código")

        try:
            self.code_combo.addItems(
                get_codes()
            )

        except Exception:
            QMessageBox.warning(
                self,
                "Códigos",
                "No se pudieron cargar los códigos del Excel activo.",
            )

    def handle_code_change(self, code: str):
        if self.code_combo.currentIndex() == 0:
            return

        product = get_product_by_code(code)

        if not product:
            return

        index = self.product_combo.findText(product)

        if index >= 0:
            self.product_combo.blockSignals(True)
            self.product_combo.setCurrentIndex(index)
            self.product_combo.blockSignals(False)   

    def handle_product_change(self, product: str):
        if self.product_combo.currentIndex() == 0:
            return

        code = get_code_by_product(product)

        if not code:
            return

        index = self.code_combo.findText(code)

        if index >= 0:
            self.code_combo.blockSignals(True)
            self.code_combo.setCurrentIndex(index)
            self.code_combo.blockSignals(False)             