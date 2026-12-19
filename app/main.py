from contextlib import asynccontextmanager
import os

from fastapi import FastAPI
import uvicorn

from database import database_connection
from routers import health, readings


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Verify TiDB Cloud connectivity on startup without running DDL
    with database_connection(autocommit=True) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    yield


app = FastAPI(title="IoT Irrigation API", lifespan=lifespan)
app.include_router(health.router)
app.include_router(readings.router)

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        log_level="info",
        reload=True
    )
