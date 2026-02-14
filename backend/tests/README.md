# Testing Guide

## Setup

Install test dependencies:
```bash
pip install -r requirements.txt
```

## Running Tests

Run all tests:
```bash
pytest
```

Run specific test file:
```bash
pytest tests/test_api.py
pytest tests/test_dataset_manager.py
pytest tests/test_tasks.py
pytest tests/test_models.py
```

Run with coverage:
```bash
pytest --cov=app --cov-report=html
```

Run specific test:
```bash
pytest tests/test_api.py::TestAPIEndpoints::test_predict_solubility_asyncio_upload
```

## Test Structure

- `test_api.py` - Tests for API endpoints (`/dataset`, `/predict_solubility_asyncio`, `/predict_solubility_multiprocessing`, websocket updates)
- `test_dataset_manager.py` - Tests for DatasetManager state/event/subscriber behavior
- `test_tasks.py` - Tests for prediction functions (asyncio and multiprocessing)
- `test_models.py` - Tests for Pydantic models

## Coverage Goals

- API endpoints: 90%+
- Business logic (tasks): 95%+
- Models: 100%
