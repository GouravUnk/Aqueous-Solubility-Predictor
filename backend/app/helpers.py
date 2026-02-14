
from email.mime.text import MIMEText
import logging
from fastapi import HTTPException
import pandas as pd
import logging
import io
import re
from .models import MoleculeRow
from .dataset_manager import dataset_manager
from .tasks import run_predictions

log = logging.getLogger(__name__)
    

def parse_and_validate_csv(contents: bytes):
    try:
        df = pd.read_csv(io.BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"CSV parsing error: {str(e)}")
    if df.empty:
        raise HTTPException(status_code=400, detail="CSV file is empty")

    def canonicalize_col(name: str) -> str:
        # Normalize header variants like `MolWt`, `mol_wt`, `MOL-WT` -> `molwt`.
        return re.sub(r"[^a-z0-9]", "", str(name).strip().lower())

    normalized_columns = [canonicalize_col(col) for col in df.columns]
    duplicates = [col for col in set(normalized_columns) if normalized_columns.count(col) > 1]
    if duplicates:
        raise HTTPException(
            status_code=400,
            detail=f"Duplicate columns after normalization: {', '.join(sorted(duplicates))}"
        )

    df.columns = normalized_columns
    log.info("CSV normalized columns: %s", df.columns.tolist())

    required_cols = {
        "smiles": "smiles",
        "molwt": "MolWt",
        "mollogp": "MolLogP",
    }
    for canonical, display in required_cols.items():
        if canonical not in df.columns:
            raise HTTPException(status_code=400, detail=f"Missing required column: {display}")
    try:
        records = df.to_dict('records')
        dataset = [MoleculeRow(row_id=i, **row) for i, row in enumerate(records)]
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Data validation failed: {str(e)}")
    return df, dataset


async def operate_and_update(dataset: list[MoleculeRow], use_multiprocessing: bool) -> None:
    """
    Component 2: Function execution and update triggering.
    """
    await run_predictions(dataset, use_multiprocessing=use_multiprocessing)
    await dataset_manager.set_dataset(dataset)
