from abc import ABC, abstractmethod

import serial

import logging
import math
import time
from itertools import product
from serial.tools import list_ports

logger = logging.getLogger(__name__)

class BalanceReader(ABC):

    @abstractmethod
    def read_weight(self) -> dict:
        pass


class SimulationBalanceReader(BalanceReader):

    def __init__(self, weight: float = 25.40):
        self.weight = weight

    def read_weight(self) -> dict:
        return {
            "weight": self.weight,
            "stable": True,
            "connected": True,
        }

    def diagnose(self, seconds: float = 5) -> bytes:
        logger.info("DIAGNOSTICO BALANZA SIMULADO: duración=%s s; no se abre hardware", seconds)
        return b""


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
            raise ValueError(
                "El puerto de la balanza no está configurado"
            )

        logger.info("Abriendo balanza: Puerto: %s | Baudrate: %s | %s%s%s | timeout=%s",
                    port, baudrate, bytesize, parity, stopbits, timeout)
        try:
            self.connection = serial.Serial(
                port=port,
                baudrate=int(baudrate),
                bytesize=int(bytesize),
                parity=parity,
                stopbits=float(stopbits),
                timeout=float(timeout),
            )
        except Exception as error:
            # pyserial puede envolver el error de Windows como texto en SerialException.
            detail = repr(error)
            if isinstance(error, FileNotFoundError) or "FileNotFoundError" in detail:
                reason = "Puerto inexistente o dispositivo desconectado"
            elif isinstance(error, PermissionError) or "PermissionError" in detail:
                reason = "Puerto ocupado o acceso denegado por Windows"
            else:
                reason = "No se pudo abrir/configurar el puerto"
            logger.exception("%s: %s", reason, port)
            raise
        logger.info("Puerto abierto correctamente: %s", self.connection.port)

    @staticmethod
    def _log_raw(raw_data: bytes) -> None:
        logger.info("Bytes recibidos: %s | RAW BALANZA: %r", len(raw_data), raw_data)
        if any(value > 127 or (value < 32 and value not in (9, 10, 13)) or value == 127
               for value in raw_data):
            logger.warning("Bytes no imprimibles/no ASCII recibidos; verificar baudrate y trama")

    def diagnose(self, seconds: float = 5) -> bytes:
        seconds = float(seconds)
        if not math.isfinite(seconds) or seconds <= 0:
            raise ValueError("diagnostic_seconds debe ser un número positivo finito")
        logger.info("DIAGNOSTICO BALANZA INICIADO")
        logger.info("Puerto: %s | Baudrate: %s | Duración: %s segundos",
                    self.connection.port, self.connection.baudrate, seconds)
        received = bytearray()
        self.diagnostic_raw = received
        original_timeout = self.connection.timeout
        try:
            if not self.connection.is_open:
                raise serial.SerialException("El puerto está cerrado")
            self.connection.timeout = 0
            deadline = time.monotonic() + seconds
            while time.monotonic() < deadline:
                waiting = self.connection.in_waiting
                if waiting:
                    raw_data = self.connection.read(waiting)
                    received.extend(raw_data)
                    self._log_raw(raw_data)
                    logger.info("RAW HEX: %s", raw_data.hex(" "))
                else:
                    time.sleep(min(0.01, max(0, deadline - time.monotonic())))
            if not received:
                logger.warning("Puerto abierto pero sin datos: No se recibieron datos durante %g segundos",
                               seconds)
            return bytes(received)
        except Exception:
            logger.exception("Error durante el diagnóstico de balanza")
            raise
        finally:
            logger.info("DIAGNOSTICO BALANZA FINALIZADO | Bytes recibidos totales: %s", len(received))
            try:
                self.connection.timeout = original_timeout
            except Exception:
                logger.exception("Error restaurando timeout de balanza")

    def read_weight(self) -> dict:
        try:
            raw_data = self.connection.readline()

            logger.info(
                "RAW BALANZA: %r",
                raw_data,
            )
            if not raw_data:
                logger.warning("Puerto abierto pero sin datos en readline; ejecutar diagnóstico RAW")
            else:
                self._log_raw(raw_data)

            raise NotImplementedError(
                "Formato de trama pendiente de implementar"
            )

        except Exception:
            logger.exception(
                "Error durante la lectura de la balanza"
            )
            raise


def create_balance_reader(
    mode: str,
    port=None,
    baudrate=None,
    bytesize=None,
    parity=None,
    stopbits=None,
    timeout=None,
) -> BalanceReader:

    if mode == "simulation":
        return SimulationBalanceReader()

    if mode == "serial":
        return SerialBalanceReader(
            port=port,
            baudrate=baudrate,
            bytesize=bytesize,
            parity=parity,
            stopbits=stopbits,
            timeout=timeout,
        )

    raise ValueError(
        f"Modo de balanza no soportado: {mode}"
    )


def diagnose_baudrates(port, baudrates: str, seconds=5, timeout=1) -> dict:
    """Escucha pasiva 8N1 en cada velocidad; conserva los RAW por baudrate."""
    try:
        rates = [int(value.strip()) for value in baudrates.split(",")]
        if not rates or any(rate <= 0 for rate in rates):
            raise ValueError
    except (ValueError, AttributeError):
        raise ValueError("diagnostic_baudrates debe contener enteros positivos separados por comas") from None
    seconds = float(seconds)
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("diagnostic_seconds debe ser un número positivo finito")

    logger.info("DIAGNOSTICO MULTI-BAUDRATE INICIADO")
    logger.info("Puerto: %s | Baudrates: %s", port, rates)
    results = {}
    for rate in rates:
        logger.info("PROBANDO BAUDRATE: %s", rate)
        reader = None
        result = {"raw": b"", "error": None}
        results[rate] = result
        try:
            reader = SerialBalanceReader(port, rate, 8, "N", 1, timeout)
            result["raw"] = reader.diagnose(seconds)
        except Exception as error:
            result["error"] = repr(error)
            logger.exception("Error en diagnóstico | Baudrate: %s", rate)
        finally:
            if reader is not None:
                result["raw"] = bytes(reader.diagnostic_raw)
                if result["raw"]:
                    logger.info("RECEPCION CONFIRMADA | Baudrate: %s | Bytes: %s",
                                rate, len(result["raw"]))
                try:
                    reader.connection.close()
                    logger.info("Puerto de diagnóstico cerrado | Baudrate: %s", rate)
                except Exception as error:
                    result["error"] = repr(error)
                    logger.exception("Error cerrando puerto | Baudrate: %s", rate)
                    # No abrir otra conexión si no se pudo confirmar el cierre.
                    break
    logger.info("DIAGNOSTICO MULTI-BAUDRATE FINALIZADO")
    logger.info("RESUMEN:")
    for rate, result in results.items():
        logger.info("%s -> %s bytes%s", rate, len(result["raw"]),
                    " | ERROR: " + result["error"] if result["error"] else "")
    return results


def _diagnostic_values(name, value, convert=str, allowed=None):
    try:
        tokens = value.split(",")
        if any(not token.strip() for token in tokens):
            raise ValueError
        values = list(dict.fromkeys(convert(token.strip()) for token in tokens))
        if allowed is not None and any(item not in allowed for item in values):
            raise ValueError
        return values
    except (ValueError, TypeError, AttributeError):
        raise ValueError(f"balance_diagnostic.{name}: lista inválida: {value!r}") from None


def diagnose_serial(ports, baudrates, bytesizes, parities, stopbits,
                    seconds_per_test, timeout=1) -> dict:
    """Prueba todas las combinaciones mediante escucha RAW, sin enviar datos."""
    ports = _diagnostic_values("ports", ports, str.upper)
    if any(not port.startswith("COM") or not port[3:].isascii()
           or not port[3:].isdigit() or int(port[3:]) <= 0 for port in ports):
        raise ValueError("balance_diagnostic.ports: se esperan puertos COM con número positivo")
    baudrates = _diagnostic_values("baudrates", baudrates, int)
    if any(rate <= 0 for rate in baudrates):
        raise ValueError("balance_diagnostic.baudrates: se esperan enteros positivos")
    bytesizes = _diagnostic_values("bytesizes", bytesizes, int, (5, 6, 7, 8))
    parities = _diagnostic_values("parities", parities, str.upper, ("N", "E", "O", "M", "S"))
    stopbits = _diagnostic_values("stopbits", stopbits, float, (1, 1.5, 2))
    try:
        seconds = float(seconds_per_test)
        timeout = float(timeout)
        if not math.isfinite(seconds) or seconds <= 0:
            raise ValueError
        if not math.isfinite(timeout) or timeout < 0:
            raise ValueError
    except (ValueError, TypeError):
        raise ValueError("seconds_per_test debe ser positivo finito y timeout no negativo finito") from None

    logger.info("DIAGNOSTICO SERIAL EXHAUSTIVO INICIADO")
    logger.info("PUERTOS DETECTADOS:")
    try:
        available = list(list_ports.comports())
        for port in available:
            logger.info("%s | %s | HWID=%s", port.device, port.description, port.hwid or "no disponible")
        if not available:
            logger.warning("No se detectaron puertos COM; se intentarán los configurados")
    except Exception:
        logger.exception("Error enumerando puertos COM; se intentarán los configurados")
    logger.info("CONFIGURACION: ports=%s | baudrates=%s | bytesizes=%s | parities=%s | "
                "stopbits=%s | seconds_per_test=%g | timeout=%g",
                ports, baudrates, bytesizes, parities, stopbits, seconds, timeout)
    count = math.prod(map(len, (ports, baudrates, bytesizes, parities, stopbits)))
    logger.info("Combinaciones: %s | Tiempo de escucha previsto: %g segundos", count, count * seconds)
    logger.info("Escucha pasiva; se conserva el buffer de entrada para no descartar bytes")
    results = {}
    for combination in product(ports, baudrates, bytesizes, parities, stopbits):
        port, rate, size, parity, stop = combination
        label = f"{port} / {rate} / {size}{parity}{stop:g}"
        logger.info("PROBANDO: %s | Duración=%g segundos", label, seconds)
        result = {"raw": b"", "error": None}
        results[combination] = result
        reader = None
        close_failed = False
        try:
            reader = SerialBalanceReader(port, rate, size, parity, stop, timeout)
            reader.diagnose(seconds)
        except Exception as error:
            result["error"] = repr(error)
            logger.exception("Error en diagnóstico: %s", label)
        finally:
            if reader is not None:
                result["raw"] = bytes(getattr(reader, "diagnostic_raw", b""))
                try:
                    reader.connection.close()
                    logger.info("Puerto de diagnóstico cerrado: %s", label)
                except Exception as error:
                    result["error"] = f"{result['error'] or ''} | cierre: {error!r}"
                    logger.exception("Error cerrando puerto: %s", label)
                    close_failed = True
            logger.info("%s | Bytes recibidos totales: %s", label, len(result["raw"]))
            if result["raw"]:
                logger.info("RECEPCION CONFIRMADA: %s", label)
        if close_failed:
            logger.error("Diagnóstico interrumpido: no se pudo confirmar el cierre del puerto")
            break

    logger.info("RESUMEN DIAGNOSTICO")
    for (port, rate, size, parity, stop), result in results.items():
        logger.info("%s / %s / %s%s%g -> %s bytes%s", port, rate, size, parity, stop,
                    len(result["raw"]), " | ERROR: " + result["error"] if result["error"] else "")
    logger.info("CONFIGURACIONES CON RECEPCION:")
    for (port, rate, size, parity, stop), result in results.items():
        if result["raw"]:
            logger.info("%s / %s / %s%s%g -> %s bytes", port, rate, size, parity, stop, len(result["raw"]))
    if not any(result["raw"] for result in results.values()):
        logger.info("RESULTADO: No se recibieron bytes en ninguna configuración probada.")
    logger.info("Combinaciones intentadas: %s de %s | Con error: %s", len(results), count,
                sum(result["error"] is not None for result in results.values()))
    logger.info("DIAGNOSTICO SERIAL EXHAUSTIVO FINALIZADO")
    return results
