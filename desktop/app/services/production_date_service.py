from datetime import datetime, time, timedelta

from config import PRODUCTION_DAY_START


def parse_time(value: str) -> time:
    return datetime.strptime(
        value,
        "%H:%M",
    ).time()


def get_production_date(
    now: datetime | None = None,
):
    if now is None:
        now = datetime.now()

    production_day_start = parse_time(
        PRODUCTION_DAY_START
    )

    production_date = now.date()

    if now.time() < production_day_start:
        production_date -= timedelta(days=1)

    return production_date