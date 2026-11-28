import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

import config
from diagnostics import run_diagnostic
from label.tspl import build_diagnostic_tspl
from services.balance import SerialBalanceReader, diagnose_baudrates
import serial
from services.printer import TSCWindowsPrinter


class HardwareDiagnosticsTests(unittest.TestCase):
    def make_balance(self, connection):
        with patch("services.balance.serial.Serial", return_value=connection):
            return SerialBalanceReader("COM1", 19200, 8, "N", 1, 1)

    def test_serial_raw_without_line_ending_and_non_ascii(self):
        connection = MagicMock(port="COM1", baudrate=19200, timeout=1, is_open=True)
        connection.in_waiting = 4
        connection.read.return_value = b"12\xff\x00"
        reader = self.make_balance(connection)
        with patch("services.balance.time.monotonic", side_effect=[0, 0, 6]):
            with self.assertLogs("services.balance", level="INFO") as logs:
                self.assertEqual(reader.diagnose(5), b"12\xff\x00")
        connection.read.assert_called_once_with(4)
        connection.write.assert_not_called()
        self.assertEqual(connection.timeout, 1)
        self.assertTrue(any("RAW BALANZA:" in line for line in logs.output))
        self.assertTrue(any("no ASCII" in line for line in logs.output))

    def test_serial_silence(self):
        connection = MagicMock(port="COM1", baudrate=9600, timeout=1, is_open=True)
        connection.in_waiting = 0
        reader = self.make_balance(connection)
        with patch("services.balance.time.monotonic", side_effect=[0, 0, 0, 6]):
            with patch("services.balance.time.sleep"):
                with self.assertLogs("services.balance") as logs:
                    self.assertEqual(reader.diagnose(5), b"")
        self.assertTrue(any("No se recibieron datos durante 5 segundos" in line for line in logs.output))
        connection.read.assert_not_called()
        connection.write.assert_not_called()

    def test_serial_open_errors_have_traceback(self):
        for error, reason in [(FileNotFoundError(2, "missing"), "inexistente"),
                              (PermissionError(13, "denied"), "ocupado")]:
            with self.subTest(error=error):
                with patch("services.balance.serial.Serial", side_effect=error):
                    with self.assertLogs("services.balance") as logs:
                        with self.assertRaises(type(error)):
                            SerialBalanceReader("COM1", 9600, 8, "N", 1, 1)
                self.assertTrue(any(reason in line and "Traceback" in line for line in logs.output))

    def test_serial_read_error_restores_timeout(self):
        connection = MagicMock(port="COM1", baudrate=9600, timeout=1, is_open=True)
        connection.in_waiting = 1
        connection.read.side_effect = OSError("disconnected")
        reader = self.make_balance(connection)
        with patch("services.balance.time.monotonic", return_value=0):
            with self.assertLogs("services.balance"):
                with self.assertRaises(OSError):
                    reader.diagnose(5)
        self.assertEqual(connection.timeout, 1)

    def test_pyserial_wrapped_windows_open_errors(self):
        for detail, reason in [("FileNotFoundError(2, 'missing', None, 2)", "inexistente"),
                               ("PermissionError(13, 'denied', None, 5)", "ocupado")]:
            with patch("services.balance.serial.Serial", side_effect=serial.SerialException(detail)):
                with self.assertLogs("services.balance") as logs:
                    with self.assertRaises(serial.SerialException):
                        SerialBalanceReader("COM1", 9600, 8, "N", 1, 1)
            self.assertTrue(any(reason in line for line in logs.output))

    def test_command_closes_serial_on_failure(self):
        reader = MagicMock()
        reader.diagnose.side_effect = OSError("disconnected")
        with patch("diagnostics.create_balance_reader", return_value=reader):
            with self.assertLogs("diagnostics"):
                self.assertEqual(run_diagnostic("balanza"), 1)
        reader.connection.close.assert_called_once()

    def test_serial_invalid_duration(self):
        reader = self.make_balance(MagicMock())
        for value in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                reader.diagnose(value)

    def test_multi_baudrates_raw_and_silence(self):
        rates = [9600, 4800, 2400, 1200, 19200]
        for payloads in ([b""] * 5,
                         [b"", b"12\xff\x00", b"", b"", b""],
                         [b"one", b"two", b"", b"", b"three"]):
            with self.subTest(payloads=payloads):
                connections = []
                for rate, raw in zip(rates, payloads):
                    connection = MagicMock(port="COM1", baudrate=rate, timeout=1, is_open=True)
                    connection.in_waiting = len(raw)
                    connection.read.return_value = raw
                    connections.append(connection)
                def open_port(**kwargs):
                    index = rates.index(kwargs["baudrate"])
                    for previous in connections[:index]:
                        previous.close.assert_called_once()
                    self.assertEqual(kwargs, dict(port="COM1", baudrate=rates[index],
                                                  bytesize=8, parity="N", stopbits=1.0, timeout=1.0))
                    return connections[index]
                ticks = []
                for raw in payloads:
                    ticks.extend([0, 0, 6] if raw else [0, 0, 0, 6])
                with patch("services.balance.serial.Serial", side_effect=open_port):
                    with patch("services.balance.time.monotonic", side_effect=ticks):
                        with patch("services.balance.time.sleep"):
                            with self.assertLogs("services.balance", level="INFO") as logs:
                                results = diagnose_baudrates("COM1", "9600,4800,2400,1200,19200")
                self.assertEqual([results[rate]["raw"] for rate in rates], payloads)
                for connection in connections:
                    connection.close.assert_called_once()
                    connection.write.assert_not_called()
                    connection.readline.assert_not_called()
                self.assertTrue(any("RESUMEN" in line for line in logs.output))

    def test_multi_open_failure_continues(self):
        connection = MagicMock(port="COM1", baudrate=4800, timeout=1, is_open=True)
        connection.in_waiting = 0
        with patch("services.balance.serial.Serial", side_effect=[OSError("busy"), connection]):
            with patch("services.balance.time.monotonic", side_effect=[0, 6]):
                with self.assertLogs("services.balance") as logs:
                    results = diagnose_baudrates("COM1", "9600,4800")
        self.assertIn("busy", results[9600]["error"])
        self.assertIsNone(results[4800]["error"])
        connection.close.assert_called_once()
        connection.write.assert_not_called()
        self.assertTrue(any("Traceback" in line for line in logs.output))

    def test_invalid_diagnostic_baudrates_never_opens_port(self):
        with patch("services.balance.serial.Serial") as open_port:
            for value in ("", "9600,", "abc", "9600,0", "-1", "9600,4800.5"):
                with self.subTest(value=value):
                    with self.assertRaisesRegex(ValueError, "diagnostic_baudrates"):
                        diagnose_baudrates("COM1", value)
            open_port.assert_not_called()

    def test_command_uses_configured_baudrates(self):
        with patch.object(config, "BALANCE_MODE", "serial"):
            settings = dict(ports="COM1", baudrates="1200,2400", bytesizes="8",
                            parities="N", stopbits="1", seconds_per_test="10")
            with patch("config.get_balance_diagnostic_settings", return_value=settings):
                with patch("diagnostics.diagnose_serial", return_value={}) as diagnose:
                    self.assertEqual(run_diagnostic("balanza"), 0)
        diagnose.assert_called_once_with(**settings, timeout=config.BALANCE_TIMEOUT)

    def test_printer_raw_job_and_byte_count(self):
        payload = build_diagnostic_tspl().encode("cp1252")
        with patch("services.printer.win32print") as spooler:
            spooler.StartDocPrinter.return_value = 42
            spooler.WritePrinter.return_value = len(payload)
            with self.assertLogs("services.printer") as logs:
                TSCWindowsPrinter("TSC TTP-2410MT").diagnose()
            spooler.OpenPrinter.assert_called_once_with("TSC TTP-2410MT")
            spooler.WritePrinter.assert_called_once_with(spooler.OpenPrinter.return_value, payload)
            self.assertEqual(spooler.StartDocPrinter.call_args.args[2][2], "RAW")
            spooler.EndDocPrinter.assert_called_once()
            spooler.ClosePrinter.assert_called_once()
        self.assertTrue(any("job_id=42" in line for line in logs.output))
        self.assertTrue(any("WritePrinter retornó:" in line for line in logs.output))
        self.assertEqual(build_diagnostic_tspl().splitlines(),
                         ['CLS', 'TEXT 30,30,"3",0,1,1,"TEST IMPRESORA"', 'PRINT 1'])

    def test_printer_partial_write_fails_and_closes(self):
        with patch("services.printer.win32print") as spooler:
            spooler.StartDocPrinter.return_value = 42
            spooler.WritePrinter.return_value = 1
            with self.assertLogs("services.printer") as logs:
                with self.assertRaises(OSError):
                    TSCWindowsPrinter("TSC TTP-2410MT").diagnose()
            spooler.ClosePrinter.assert_called_once()
        self.assertTrue(any("Traceback" in line for line in logs.output))

    def test_printer_rejected_job(self):
        with patch("services.printer.win32print") as spooler:
            spooler.StartDocPrinter.return_value = 0
            with self.assertLogs("services.printer"):
                with self.assertRaises(OSError):
                    TSCWindowsPrinter("TSC TTP-2410MT").diagnose()
            spooler.WritePrinter.assert_not_called()
            spooler.ClosePrinter.assert_called_once()

    def test_simulation_never_opens_hardware(self):
        with patch.object(config, "BALANCE_MODE", "simulation"):
            with patch.object(config, "PRINTER_MODE", "simulation"):
                with patch("services.balance.serial.Serial") as serial_open:
                    with patch("services.printer.win32print.OpenPrinter") as printer_open:
                        self.assertEqual(run_diagnostic("balanza"), 0)
                        self.assertEqual(run_diagnostic("impresora"), 0)
        serial_open.assert_not_called()
        printer_open.assert_not_called()


if __name__ == "__main__":
    unittest.main()
