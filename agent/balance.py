from abc import ABC, abstractmethod
import serial
import logging

logger = logging.getLogger(__name__)

class BalanceReader(ABC):
    @abstractmethod
    def read_weight(self) -> float:
        pass


class SimulationBalanceReader(BalanceReader):
    def __init__(self, weight: float = 25.40):
        self.weight = weight

    def read_weight(self) -> float:
        return self.weight

class SerialBalanceReader(BalanceReader):
    def __init__(
        self,
        port,
        baudrate,
        bytesize,
        parity,
        stopbits,
        timeout,
    ):
        if not port:
            raise ValueError("BALANCE_PORT no está configurado")

        self.connection = serial.Serial(
            port=port,
            baudrate=int(baudrate),
            bytesize=int(bytesize),
            parity=parity,
            stopbits=float(stopbits),
            timeout=float(timeout),
        )

    def read_weight(self) -> float:
        raw_data = self.connection.readline()

        logger.info("RAW BALANZA: %r", raw_data)

        raise NotImplementedError(
            "Trama recibida correctamente. "
            "Falta implementar el parser del peso."
        ) 

def create_balance_reader(
    mode: str,
    port: str = "",
    baudrate: str = "",
    bytesize: str = "",
    parity: str = "",
    stopbits: str = "",
    timeout: str = "1",
) -> BalanceReader:
    if mode == "simulation":
        return SimulationBalanceReader()

    if mode == "serial":
        return SerialBalanceReader(
            port=port,
            baudrate=int(baudrate),
            bytesize=int(bytesize),
            parity=parity,
            stopbits=float(stopbits),
            timeout=float(timeout),
        )

    raise ValueError(
        f"Modo de balanza no soportado: {mode}"
    )  