# IoT Irrigation API

A FastAPI service that accepts a sensor reading from one ESP32 node, predicts
whether watering is needed, stores the reading in TiDB Cloud, and returns the
watering decision to the device.

## Project structure

```text
app/
  main.py                   FastAPI app and startup connectivity check
  config.py                 Model path configuration
  database.py               TiDB/PyMySQL connection and transaction helpers
  schemas.py                Pydantic request and response models
  routers/
    health.py               Health endpoint
    readings.py             Sensor-reading endpoint
  services/
    prediction.py           Joblib model loading and inference
    readings.py             Node validation and database writes
model/
  irrigation_model.joblib   Trained watering-state model
scripts/
  mock_iot_nodes.sql        Example SQL fixture for test nodes
tests/
  test_readings.py          Unit tests
logs/
  watering.log              Rotating watering log
```

## Requirements

- Python 3.10 or newer
- A TiDB Cloud or MySQL-compatible database
- An existing `iot_nodes` table and an existing database schema for
  `sensor_data` and `watering_logs`

Install dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Database configuration

The application loads environment variables from a `.env` file in the project
root or from `app/.env`. Set the TiDB variables:

```dotenv
TIDB_HOST=your-tidb-host
TIDB_PORT=4000
TIDB_USER=your-user
TIDB_PASSWORD=your-password
TIDB_DB_NAME=your-database
```

The short names `HOST`, `PORT`, `USER`, `PASSWORD`, and `DB_NAME` are accepted
as fallbacks. `TIDB_PORT` must be a valid port number.

The startup lifecycle runs `SELECT 1` to verify database connectivity. The API
does not create or migrate database tables. You must provide the required
tables and node records before starting the service.

## Model configuration

By default, the application loads:

```text
model/irrigation_model.joblib
```

Override it with:

```dotenv
IRRIGATION_MODEL_PATH=C:\absolute\path\to\irrigation_model.joblib
```

The joblib file may be a scikit-learn-compatible model or a dictionary containing:

- `model`: an object with a `predict()` method
- `features`: optional ordered feature names
- `classes`: optional class metadata

The API reads `[soil_moisture, temperature, humidity]` and validates that the
prediction is exactly `0` or `1`. Built-in feature-name mapping is provided for
the names `Soil Moisture`, `Temperature`, and `Air Humidity`. Other model
feature names must match the keys used by `FEATURE_MAP` or be the API field
names `soil_moisture`, `temperature`, and `humidity`.

Joblib loading uses pickle serialization. Only load model files you trust.

## Run the API

From the project root, run:

```powershell
cd app
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Interactive documentation is available at:

- `http://localhost:8000/docs`
- `http://localhost:8000/redoc`

## Health check

```text
GET /health
```

Example response:

```json
{
  "status": true,
  "model_configured": true
}
```

`model_configured` only reports whether the configured model path exists or a
model has already been loaded.

## Send a sensor reading

```text
POST /api/readings
Content-Type: application/json
```

The request object must contain exactly one node ID. The node must already exist
and be active in `iot_nodes`.

```json
{
  "12": {
    "soil_moisture": 24.5,
    "temperature": 21.0,
    "humidity": 55.0
  }
}
```

Example response:

```json
{
  "node_id": 12,
  "sensor_data_id": 42,
  "watering_state": 1,
  "timestamp": "2026-12-19T12:36:56.793000+00:00"
}
```

`watering_state` is `1` to trigger watering and `0` otherwise.

On success, the service writes the sensor reading to `sensor_data` and appends
the irrigation decision to `logs/watering.log`. Override the log location with
`WATERING_LOG_PATH`.

## HTTP errors

- `422`: malformed payload or invalid node ID
- `404`: node is not registered
- `403`: node is inactive
- `503`: model file is not configured
- `502`: model prediction is invalid

## Test nodes

`scripts/mock_iot_nodes.sql` contains example rows for MySQL-compatible
databases. It is test data only; the API never creates or registers nodes.
Use this fixture only in a development/test database.

The file currently uses SQLite-style `INSERT OR IGNORE` syntax, so convert that
statement to `INSERT IGNORE INTO` when applying it to TiDB or MySQL.

## Tests

Run the test suite from the project root:

```powershell
python -m unittest discover -s tests
```
