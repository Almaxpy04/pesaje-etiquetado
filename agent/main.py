import requests
import time 
from logging_config import setup_logging

from config import (
    AGENT_TOKEN,
    BACKEND_URL,
    BALANCE_MODE,
    PRINTER_MODE,
    STATION_ID,
    PRINTER_NAME,
    BALANCE_PORT,
    BALANCE_BAUDRATE,
    BALANCE_BYTESIZE,
    BALANCE_PARITY,
    BALANCE_STOPBITS,
    BALANCE_TIMEOUT,
    BALANCE_FORMAT,
    BALANCE_TRANSMISSION_MODE,
)
from printer import create_label_printer
from balance import create_balance_reader

logger = setup_logging()

def send_status(weight: float):
    url = f"{BACKEND_URL}/agent/status"

    headers = {
        "Authorization": f"Bearer {AGENT_TOKEN}",
    }

    payload = {
        "station_id": STATION_ID,
        "balance_mode": BALANCE_MODE,
        "printer_mode": PRINTER_MODE,
        "weight_kg": weight,
    }

    response = requests.post(
        url,
        json=payload,
        headers=headers,
        timeout=5,
    )

    response.raise_for_status()

    return response.json()


def main():
    logger.info("Agente iniciado")
    logger.info("Backend: %s", BACKEND_URL)
    logger.info("Estación: %s", STATION_ID)
    logger.info("Balanza: %s", BALANCE_MODE)
    logger.info("Puerto balanza: %s", BALANCE_PORT)
    logger.info(
        "Configuración serial: %s baud, %s%s%s",
        BALANCE_BAUDRATE,
        BALANCE_BYTESIZE,
        BALANCE_PARITY,
        BALANCE_STOPBITS,
    )
    logger.info("Formato balanza: %s", BALANCE_FORMAT)
    logger.info(
        "Transmisión balanza: %s",
        BALANCE_TRANSMISSION_MODE,
    )
    logger.info("Impresora: %s", PRINTER_MODE)

    balance = create_balance_reader(
        BALANCE_MODE,
        BALANCE_PORT,
        BALANCE_BAUDRATE,
        BALANCE_BYTESIZE,
        BALANCE_PARITY,
        BALANCE_STOPBITS,
        BALANCE_TIMEOUT,
    )

    printer = create_label_printer(
        PRINTER_MODE,
        PRINTER_NAME,
    )

    last_status_time = 0

    while True:
        try:
            current_time = time.time()

            if current_time - last_status_time >= 10:
                weight = balance.read_weight()

                result = send_status(weight)

                logger.info(
                    "Estado enviado correctamente: %s - Peso: %.2f kg",
                    result["station_id"],
                    weight,
                )

                last_status_time = current_time

            weight_request_data = get_next_weight_request()
            weight_request = weight_request_data.get("request")

            if weight_request:
                weight = balance.read_weight()

                logger.info(
                    "Solicitud de peso recibida - Peso leído: %.2f kg",
                    weight,
                )

                result = complete_weight_request(weight)

                logger.info(
                    "Solicitud de peso completada: %.2f kg",
                    result["weight_kg"],
                )

            print_data = get_next_print_job()
            job = print_data.get("job")

            if job:
                try:
                    process_print_job(job, printer)

                    complete_result = complete_print_job(job["id"])

                    logger.info(
                        "Trabajo %s completado: %s",
                        job["id"],
                        complete_result["status"],
                    )

                except Exception:
                    logger.exception(
                        "Error al procesar trabajo %s",
                        job["id"],
                    )

                    fail_result = fail_print_job(job["id"])

                    logger.info(
                        "Trabajo %s marcado como: %s",
                        job["id"],
                        fail_result["status"],
                    )

        except requests.RequestException as error:
            logger.error(
                "No se pudo comunicar con el servidor: %s",
                error,
            )

        time.sleep(1)

def get_next_print_job():
    url = f"{BACKEND_URL}/print/next"

    headers = {
        "Authorization": f"Bearer {AGENT_TOKEN}",
    }

    params = {
        "station_id": STATION_ID,
    }

    response = requests.get(
        url,
        headers=headers,
        params=params,
        timeout=5,
    )

    response.raise_for_status()

    return response.json()


def complete_print_job(job_id: int):
    url = f"{BACKEND_URL}/print/{job_id}/complete"

    headers = {
        "Authorization": f"Bearer {AGENT_TOKEN}",
    }

    response = requests.post(
        url,
        headers=headers,
        timeout=5,
    )

    response.raise_for_status()

    return response.json()    

def fail_print_job(job_id: int):
    url = f"{BACKEND_URL}/print/{job_id}/fail"

    headers = {
        "Authorization": f"Bearer {AGENT_TOKEN}",
    }

    response = requests.post(
        url,
        headers=headers,
        timeout=5,
    )

    response.raise_for_status()

    return response.json()

def process_print_job(
    job: dict,
    printer,
):
    logger.info(
    "Procesando trabajo %s",
    job["id"],
    )

    printer.print_label(job["label"]) 

def get_next_weight_request():
    url = f"{BACKEND_URL}/agent/weight-request/next"

    headers = {
        "Authorization": f"Bearer {AGENT_TOKEN}",
    }

    params = {
        "station_id": STATION_ID,
    }

    response = requests.get(
        url,
        headers=headers,
        params=params,
        timeout=5,
    )

    response.raise_for_status()

    return response.json() 

def complete_weight_request(weight: float):
    url = f"{BACKEND_URL}/agent/weight-request/complete"

    headers = {
        "Authorization": f"Bearer {AGENT_TOKEN}",
    }

    params = {
        "station_id": STATION_ID,
    }

    payload = {
        "weight_kg": weight,
    }

    response = requests.post(
        url,
        headers=headers,
        params=params,
        json=payload,
        timeout=5,
    )

    response.raise_for_status()

    return response.json()   

if __name__ == "__main__":
    main()