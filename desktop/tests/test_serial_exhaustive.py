import configparser
import itertools
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, PropertyMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

import config
from diagnostics import run_diagnostic
from services.balance import diagnose_serial


class ExhaustiveSerialTests(unittest.TestCase):
    settings = dict(ports="COM1", baudrates="1200,9600", bytesizes="8",
                    parities="N", stopbits="1", seconds_per_test="10")

    def run_matrix(self, payloads, **overrides):
        settings = dict(self.settings, **overrides)
        connections = []
        ticks = []
        for payload in payloads:
            connection = MagicMock(port="COM1", baudrate=9600, timeout=1, is_open=True)
            connection.in_waiting = len(payload)
            connection.read.return_value = payload
            connections.append(connection)
            ticks.extend([0, 0, 11] if payload else [0, 11])

        def open_port(**kwargs):
            index = len(open_port.calls)
            for previous in connections[:index]:
                previous.close.assert_called_once()
            open_port.calls.append(kwargs)
            return connections[index]

        open_port.calls = []
        available = [SimpleNamespace(device="COM1", description="Communications Port", hwid="ACPI\\PNP0501")]
        with patch("services.balance.list_ports.comports", return_value=available) as enumerate_ports:
            with patch("services.balance.serial.Serial", side_effect=open_port):
                with patch("services.balance.time.monotonic", side_effect=ticks):
                    with self.assertLogs("services.balance", level="INFO") as logs:
                        results = diagnose_serial(**settings)
        enumerate_ports.assert_called_once_with()
        for connection in connections:
            connection.close.assert_called_once()
            connection.write.assert_not_called()
            connection.readline.assert_not_called()
            connection.reset_input_buffer.assert_not_called()
            connection.reset_output_buffer.assert_not_called()
            connection.send_break.assert_not_called()
        return results, "\n".join(logs.output), open_port.calls

    def test_all_silent_and_port_inventory(self):
        results, log, calls = self.run_matrix([b"", b""])
        self.assertEqual([call["baudrate"] for call in calls], [1200, 9600])
        self.assertEqual([result["raw"] for result in results.values()], [b"", b""])
        self.assertIn("COM1 | Communications Port | HWID=ACPI", log)
        self.assertIn("No se recibieron datos durante 10 segundos", log)
        summary = log.split("RESUMEN DIAGNOSTICO", 1)[1]
        for rate in (1200, 9600):
            self.assertIn(f"COM1 / {rate} / 8N1 -> 0 bytes", summary)
        self.assertIn("No se recibieron bytes en ninguna configuración probada", summary)

    def test_one_and_multiple_receptions_without_terminators(self):
        for payloads in ([b"", b"12\xff\x00"], [b"one", b"two"]):
            with self.subTest(payloads=payloads):
                results, log, _ = self.run_matrix(payloads)
                self.assertEqual([result["raw"] for result in results.values()], payloads)
                received = log.split("CONFIGURACIONES CON RECEPCION:", 1)[1]
                for rate, raw in zip((1200, 9600), payloads):
                    line = f"COM1 / {rate} / 8N1 -> {len(raw)} bytes"
                    if raw:
                        self.assertIn(line, received)
                        self.assertIn(f"RAW BALANZA: {raw!r}", log)
                        self.assertIn(f"RAW HEX: {raw.hex(' ')}", log)
                    else:
                        self.assertNotIn(line, received)
                self.assertNotIn("No se recibieron bytes en ninguna", log)

    def test_cartesian_product_multiple_ports_and_formats(self):
        expected = list(itertools.product(["COM1", "COM2"], [1200, 9600], [7, 8], ["N", "E"], [1.0, 2.0]))
        results, log, calls = self.run_matrix([b""] * len(expected), ports="COM1,COM2",
                                             bytesizes="7,8", parities="N,E", stopbits="1,2")
        self.assertEqual(list(results), expected)
        actual = [(call["port"], call["baudrate"], call["bytesize"], call["parity"], call["stopbits"])
                  for call in calls]
        self.assertEqual(actual, expected)
        self.assertIn("Combinaciones intentadas: 32 de 32 | Con error: 0", log)

    def test_open_errors_continue_and_are_in_summary(self):
        for error in (FileNotFoundError("missing"), PermissionError("busy")):
            with self.subTest(error=error):
                connection = MagicMock(port="COM1", baudrate=9600, timeout=1, is_open=True)
                connection.in_waiting = 0
                with patch("services.balance.list_ports.comports", return_value=[]):
                    with patch("services.balance.serial.Serial", side_effect=[error, connection]):
                        with patch("services.balance.time.monotonic", side_effect=[0, 11]):
                            with self.assertLogs("services.balance", level="INFO") as logs:
                                results = diagnose_serial(**self.settings)
                self.assertIn(repr(error), next(iter(results.values()))["error"])
                self.assertIsNone(list(results.values())[1]["error"])
                connection.close.assert_called_once()
                connection.write.assert_not_called()
                log = "\n".join(logs.output)
                self.assertIn("Traceback", log)
                self.assertIn("inexistente" if isinstance(error, FileNotFoundError) else "ocupado", log)
                self.assertIn("Con error: 1", log)

    def test_read_error_preserves_partial_raw_closes_and_continues(self):
        first = MagicMock(port="COM1", baudrate=1200, timeout=1, is_open=True)
        type(first).in_waiting = PropertyMock(side_effect=[3, OSError("disconnected")])
        first.read.return_value = b"raw"
        second = MagicMock(port="COM1", baudrate=9600, timeout=1, is_open=True)
        second.in_waiting = 0
        with patch("services.balance.list_ports.comports", return_value=[]):
            with patch("services.balance.serial.Serial", side_effect=[first, second]):
                with patch("services.balance.time.monotonic", side_effect=[0, 0, 0, 0, 11]):
                    with self.assertLogs("services.balance", level="INFO") as logs:
                        results = diagnose_serial(**self.settings)
        first_result, second_result = results.values()
        self.assertEqual(first_result["raw"], b"raw")
        self.assertIn("disconnected", first_result["error"])
        self.assertIsNone(second_result["error"])
        self.assertIn("COM1 / 1200 / 8N1 -> 3 bytes | ERROR", "\n".join(logs.output))
        for connection in (first, second):
            connection.close.assert_called_once()
            connection.write.assert_not_called()

    def test_close_failure_stops_before_next_open(self):
        connection = MagicMock(port="COM1", baudrate=1200, timeout=1, is_open=True)
        connection.in_waiting = 0
        connection.close.side_effect = OSError("close failed")
        with patch("services.balance.list_ports.comports", return_value=[]):
            with patch("services.balance.serial.Serial", return_value=connection) as open_port:
                with patch("services.balance.time.monotonic", side_effect=[0, 11]):
                    with self.assertLogs("services.balance", level="INFO") as logs:
                        results = diagnose_serial(**self.settings)
        open_port.assert_called_once()
        connection.write.assert_not_called()
        self.assertEqual(len(results), 1)
        self.assertIn("Combinaciones intentadas: 1 de 2 | Con error: 1", "\n".join(logs.output))

    def test_invalid_settings_do_not_open_or_enumerate(self):
        invalid = dict(ports=["", "COM0", "COMx", "COM1,", "tty0"],
                       baudrates=["", "0", "-1", "nan", "9600,"],
                       bytesizes=["9", "8.0", ""], parities=["X", ""],
                       stopbits=["0", "nan", "1,", "3"],
                       seconds_per_test=["0", "-1", "nan", "inf", "abc"],
                       timeout=["-1", "inf", "nan", "abc"])
        with patch("services.balance.serial.Serial") as open_port:
            with patch("services.balance.list_ports.comports") as enumerate_ports:
                for key, values in invalid.items():
                    for value in values:
                        with self.subTest(key=key, value=value):
                            with self.assertRaises(ValueError):
                                diagnose_serial(**dict(self.settings, **{key: value}))
        open_port.assert_not_called()
        enumerate_ports.assert_not_called()

    def test_listing_failure_still_attempts_configured_port(self):
        with patch("services.balance.list_ports.comports", side_effect=OSError("inventory failed")):
            with patch("services.balance.serial.Serial", side_effect=FileNotFoundError("missing")) as open_port:
                with self.assertLogs("services.balance", level="INFO") as logs:
                    results = diagnose_serial(**self.settings)
        self.assertEqual(open_port.call_count, 2)
        self.assertEqual(len(results), 2)
        self.assertIn("Error enumerando puertos COM", "\n".join(logs.output))

    def test_external_config_and_legacy_fallback(self):
        parser = configparser.ConfigParser()
        parser.read_string("[balance_diagnostic]\nports=COM2,COM3\nbaudrates=38400\n"
                           "bytesizes=7,8\nparities=N,E\nstopbits=1,2\nseconds_per_test=12\n")
        with patch.object(config, "config", parser):
            settings = config.get_balance_diagnostic_settings()
        self.assertEqual(settings["ports"], "COM2,COM3")
        self.assertEqual(settings["seconds_per_test"], "12")
        self.assertEqual(settings["parities"], "N,E")
        with patch.object(config, "config", configparser.ConfigParser()):
            settings = config.get_balance_diagnostic_settings()
        self.assertEqual(settings["ports"], config.BALANCE_PORT)
        self.assertEqual(settings["baudrates"], config.BALANCE_DIAGNOSTIC_BAUDRATES)

    def test_command_error_exit_status(self):
        with patch.object(config, "BALANCE_MODE", "serial"):
            with patch("diagnostics.diagnose_serial", return_value={"test": {"error": "busy"}}):
                self.assertEqual(run_diagnostic("balanza"), 1)


if __name__ == "__main__":
    unittest.main()
