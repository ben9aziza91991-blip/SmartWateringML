from fastapi import APIRouter, HTTPException

from schemas import ReadingResponse, SensorReading
from services.readings import process_reading

router = APIRouter(prefix="/api", tags=["readings"])


@router.post("/readings", response_model=ReadingResponse)
def receive_reading(payload: dict[str, SensorReading]) -> ReadingResponse:
    if len(payload) != 1:
        raise HTTPException(
            status_code=422,
            detail="Send exactly one IoT node reading per request.",
        )

    node_key, reading = next(iter(payload.items()))
    try:
        node_id = int(node_key)
    except ValueError as error:
        raise HTTPException(status_code=422, detail="The node key must be an integer ID.") from error
    if str(node_id) != node_key:
        raise HTTPException(status_code=422, detail="The node ID must be a positive integer.")

    return process_reading(node_id, reading)
