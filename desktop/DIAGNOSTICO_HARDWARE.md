# Diagnóstico de hardware

Los comandos leen el mismo `config.ini` que la aplicación y no abren la UI ni
cargan Excel. Sin argumentos, la aplicación conserva su flujo habitual.
No hay dependencias nuevas. No se implementa un parser de peso.

## Prueba local segura

Desde la raíz del proyecto, con ambos modos en `simulation`:

```powershell
desktop/.venv32/Scripts/python.exe desktop/app/main.py --diagnostico impresora
desktop/.venv32/Scripts/python.exe desktop/app/main.py --diagnostico balanza
Get-Content desktop/logs/sistema_pesaje.log -Tail 80
```

La simulación registra el TSPL de prueba y no abre impresora ni puerto serial.
La prueba simulada de balanza termina inmediatamente, sin inventar bytes.

## Producción

Reconstruir primero el ejecutable con el entorno x86 y el `.spec` habitual:

```powershell
Set-Location desktop
.venv32/Scripts/python.exe -m PyInstaller SistemaPesaje32.spec
```

Usar `config.ini` junto al ejecutable; en ejecución desde código se usa
`desktop/config.ini`. El ejecutable anterior no contiene estos comandos.
Para probar cada dispositivo, cambiar únicamente su modo en ese archivo:

```ini
[balance]
mode = serial
port = COM1
baudrate = 9600
bytesize = 8
parity = N
stopbits = 1
timeout = 1
diagnostic_seconds = 5

[printer]
mode = windows
name = TSC TTP-2410MT
```

`9600` es el valor actual de configuración, todavía no confirmado para la
GC LR-22. Para ensayar otro baudrate, editar ese valor y repetir el comando.
No hay barrido automático ni transmisión hacia la balanza.
Mantener la sección `[production]` existente sin cambios.

Desde la carpeta del ejecutable reconstruido:

```powershell
Start-Process -FilePath .\SistemaPesaje32.exe -ArgumentList '--diagnostico impresora' -WindowStyle Hidden -Wait
Start-Process -FilePath .\SistemaPesaje32.exe -ArgumentList '--diagnostico balanza' -WindowStyle Hidden -Wait
Get-Content .\logs\sistema_pesaje.log -Tail 100
```

Cerrar la aplicación normal y otras herramientas seriales antes de la prueba
de balanza: la aplicación normal en modo `serial` ya mantiene COM1 abierto.
Volver a `simulation` para desactivar hardware real en pruebas posteriores.

## Interpretación

- Impresora: nombre exacto, bytes preparados, ID del trabajo RAW y retorno de
  `WritePrinter`. Una escritura incompleta se considera error. La aceptación
  del spooler no demuestra impresión física; comprobar que salga la etiqueta.
  La plantilla usa solamente `CLS`, `TEXT` y `PRINT`: utiliza el tamaño actual
  de etiqueta, sin calibrar ni guardar configuración.
- Balanza: apertura correcta, puerto inexistente/desconectado, puerto ocupado
  o acceso denegado, RAW de cada bloque, total de bytes y aviso de silencio.
  Windows puede usar el mismo error para puerto ocupado y permisos insuficientes;
  el traceback conserva el detalle original.
- Bytes no ASCII o controles no imprimibles producen un aviso; esto permite
  revisar baudrate/trama, pero no confirma por sí solo cuál es la causa.
- La escucha usa `in_waiting` y lectura no bloqueante, sin terminadores ni
  parsing, durante aproximadamente `diagnostic_seconds`. No limpia el buffer,
  restaura el timeout y cierra el puerto al finalizar el comando.
- El código de salida es 1 ante excepción y 0 si la prueba termina; silencio
  serial también termina con 0 y queda señalado en el log.

## Verificación automatizada

Desde la raíz:

```powershell
desktop/.venv32/Scripts/python.exe -m unittest discover -s desktop/tests -v
```

Las pruebas reemplazan las APIs de hardware con mocks y no usan dispositivos.
