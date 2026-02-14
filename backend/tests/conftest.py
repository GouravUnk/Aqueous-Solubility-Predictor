"""Shared pytest fixtures for all test modules."""

import asyncio
from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.dataset_manager import dataset_manager
from app.main import app
from app.models import MoleculeRow


@pytest.fixture(autouse=True)
def reset_dataset_manager_state():
    """Ensure dataset manager state does not leak between tests."""
    dataset_manager._dataset = []
    dataset_manager._version = 0
    dataset_manager._updated_at = None
    dataset_manager._update_event = asyncio.Event()
    dataset_manager._subscribers = set()
    yield
    dataset_manager._dataset = []
    dataset_manager._version = 0
    dataset_manager._updated_at = None
    dataset_manager._update_event = asyncio.Event()
    dataset_manager._subscribers = set()


@pytest.fixture
def client():
    """Create a test client for FastAPI app."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def sample_csv():
    """Load a sample from chembl_50k_10cols.csv file for testing (10 rows)."""
    csv_path = Path(__file__).parent.parent / "tests" / "data" / "chembl_50k_10cols.csv"
    df = pd.read_csv(csv_path).head(10)
    csv_buffer = BytesIO()
    df.to_csv(csv_buffer, index=False)
    csv_buffer.seek(0)
    return csv_buffer


@pytest.fixture
def large_csv():
    """Load a larger sample from chembl_50k_10cols.csv file (100 rows)."""
    csv_path = Path(__file__).parent.parent / "tests" / "data" / "chembl_50k_10cols.csv"
    df = pd.read_csv(csv_path).head(100)
    csv_buffer = BytesIO()
    df.to_csv(csv_buffer, index=False)
    csv_buffer.seek(0)
    return csv_buffer


@pytest.fixture
def full_dataset_csv():
    """Load the full chembl_50k_10cols.csv file for comprehensive testing."""
    csv_path = Path(__file__).parent.parent / "tests" / "data" / "chembl_50k_10cols.csv"
    with open(csv_path, "rb") as f:
        return BytesIO(f.read())


@pytest.fixture
def sample_molecule():
    """Load a sample molecule from chembl_50k_10cols.csv."""
    csv_path = Path(__file__).parent.parent / "tests" / "data" / "chembl_50k_10cols.csv"
    df = pd.read_csv(csv_path, nrows=1)
    df.columns = df.columns.str.lower()
    row = df.iloc[0]
    return MoleculeRow(row_id=0, **row)


@pytest.fixture
def sample_dataset():
    """Load a sample dataset from chembl_50k_10cols.csv (first 10 rows)."""
    csv_path = Path(__file__).parent.parent / "tests" / "data" / "chembl_50k_10cols.csv"
    df = pd.read_csv(csv_path, nrows=10)
    df.columns = df.columns.str.lower()
    return [MoleculeRow(row_id=i, **row) for i, row in df.iterrows()]


@pytest.fixture
def sample_row_data():
    """Load a sample row from chembl_50k_10cols.csv as dict."""
    csv_path = Path(__file__).parent.parent / "tests" / "data" / "chembl_50k_10cols.csv"
    df = pd.read_csv(csv_path, nrows=1)
    df.columns = df.columns.str.lower()
    return df.iloc[0].to_dict()
