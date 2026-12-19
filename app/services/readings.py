from datetime import datetime, timezone
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from config import BASE_DIR
from database import database_connection
from schemas import ReadingResponse, SensorReading
from services.prediction import load_model, predict_watering_state

WATERING_LOG_PATH = Path(
    os.getenv("WATERING_LOG_PATH", str(BASE_DIR / "logs" / "watering.log"))
)


def _get_watering_logger() -> logging.Logger:
    logger = logging.getLogger("smartwatering.watering")
    if logger.handlers:
        return logger

    WATERING_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(
        WATERING_LOG_PATH,
        maxBytes=1_048_576,
        backupCount=5,
        encoding="utf-8",
    )
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger


def process_reading(
    node_id: int,
    reading: SensorReading,
    model: Any | None = None,
) -> ReadingResponse:
    if node_id <= 0:
        raise HTTPException(status_code=422, detail="The node ID must be a positive integer.")

    timestamp = datetime.now(timezone.utc)
    timestamp_text = timestamp.isoformat()

    with database_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT is_active FROM iot_nodes WHERE id = %s",
                (node_id,),
            )
            node = cursor.fetchone()
            if node is None:
                raise HTTPException(status_code=404, detail="This IoT node is not registered.")
            if int(node["is_active"]) != 1:
                raise HTTPException(status_code=403, detail="This IoT node is inactive.")

            if model is None:
                model = load_model()
            try:
                watering_state = int(predict_watering_state(reading, model))
            except ValueError as error:
                raise HTTPException(status_code=502, detail=str(error)) from error

            if watering_state not in (0, 1):
                raise HTTPException(
                    status_code=502,
                    detail="Model returned invalid watering state (expected 0 or 1).",
                )

            cursor.execute(
                """
                INSERT INTO sensor_data (
                    iot_node_id, soil_moisture, temperature, humidity, timestamp
                ) VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    node_id,
                    reading.soil_moisture,
                    reading.temperature,
                    reading.humidity,
                    timestamp_text,
                ),
            )
            sensor_data_id = int(cursor.lastrowid)

    _get_watering_logger().info(
        "%s | node_id=%s | sensor_data_id=%s | state=%s | triggered_by=model | moisture=%s | temperature=%s | humidity=%s",
        timestamp_text,
        node_id,
        sensor_data_id,
        watering_state,
        reading.soil_moisture,
        reading.temperature,
        reading.humidity,
    )

    return ReadingResponse(
        node_id=node_id,
        sensor_data_id=sensor_data_id,
        watering_state=watering_state,
        timestamp=timestamp,
    )