# Solubility Predictor

This project predicts molecular solubility from CSV input.

It includes:
- a FastAPI backend for validation and prediction
- a React + TypeScript frontend for uploading files and viewing results
- adaptive processing logic:
  - `asyncio` for smaller files
  - `multiprocessing` for larger files

## What It Does

1. Upload a CSV file with molecular features.
2. Preview the first 100 rows in the UI.
3. Run prediction in the backend.
4. Download the result CSV with an added `predicted_solubility` column.

## Stack

- Backend: FastAPI, Pydantic
- Frontend: React, TypeScript, Vite
- Runtime: Docker / Docker Compose (recommended)

## Run with Docker (Recommended)

### Prerequisite
- Docker Desktop (with Compose V2)

### Start
```bash
docker compose up
```

### Run in background
```bash
docker compose up -d
```

### Logs
```bash
docker compose logs -f backend
docker compose logs -f frontend
```

### Stop
```bash
docker compose down
```

### URLs
- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000`
- OpenAPI docs: `http://localhost:8000/docs`

## Run Without Docker

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## API

### `POST /predict_solubility_asyncio`
Accepts a CSV file (`multipart/form-data`) and returns a CSV response with `predicted_solubility`.

### `POST /predict_solubility_multiprocessing`
Accepts a CSV file (`multipart/form-data`) and returns a CSV response with `predicted_solubility`.

### `GET /dataset`
Returns the current in-memory dataset state:

```json
{
  "version": 1,
  "updated_at": "2026-02-14T12:00:00+00:00",
  "count": 10,
  "dataset": []
}
```

### `WS /ws/dataset-updates`
WebSocket endpoint for real-time dataset notifications.

On connect, server immediately sends:
- `event: "dataset_snapshot"` with current dataset state.

After each dataset update, server sends:
- `event: "dataset_updated"` with latest dataset state.

Message shape:
```json
{
  "event": "dataset_snapshot",
  "data": {
    "version": 1,
    "updated_at": "2026-02-14T12:00:00+00:00",
    "count": 10,
    "dataset": []
  }
}
```

### CSV Input Requirements

Required fields in input CSV:
- `smiles`
- `mol_wt` or `molwt`
- `mol_log_p` or `mollogp`
- `tpsa`
- `num_h_donors` or `numhdonors`
- `num_h_acceptors` or `numhacceptors`
- `ring_count` or `ringcount`
- `heavy_atom_count` or `heavyatomcount`

Notes:
- column names are case-insensitive
- both snake_case and compact aliases are supported

Example (`asyncio` endpoint):
```bash
curl -X POST "http://localhost:8000/predict_solubility_asyncio" \
  -F "file=@molecules.csv"
```

## Processing Strategy

- Files with fewer than `10,000` rows use `asyncio`.
- Files with `10,000+` rows use `multiprocessing`.

Current backend limits:
- Max file size: `100 MB`
- Threshold: `10,000` rows

## Tests

```bash
cd backend
pytest
```

With coverage:
```bash
pytest --cov=app --cov-report=html
```

Single test file:
```bash
pytest tests/test_api.py -v
```

## Unit Tests Added

Current backend unit/integration test modules:
- `backend/tests/test_models.py`: Validates `MoleculeRow` schema and `SolubilityEnum` behavior.
- `backend/tests/test_tasks.py`: Validates async and multiprocessing prediction flows and output classes.
- `backend/tests/test_dataset_manager.py`: Validates dataset state/version updates, subscriber notifications, and watch-loop update propagation.
- `backend/tests/test_api.py`: Validates current API endpoints (`/dataset`, prediction endpoints, and websocket snapshot/update behavior).

Test isolation setup:
- `backend/tests/conftest.py` resets shared dataset manager state between tests to avoid state leakage.
