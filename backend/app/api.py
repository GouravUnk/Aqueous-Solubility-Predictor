import io
import logging

import pandas as pd
from fastapi import (
    APIRouter,
    File,
    HTTPException,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.responses import StreamingResponse

from .dataset_manager import dataset_manager
from .helpers import parse_and_validate_csv
from .helpers import operate_and_update


log = logging.getLogger(__name__)

router = APIRouter()


@router.get("/dataset")
async def get_dataset():
    """
    Returns the current in-memory dataset state.
    """
    return await dataset_manager.get_state()


@router.websocket("/ws/dataset-updates")
async def dataset_updates_socket(websocket: WebSocket):
    await websocket.accept()
    subscriber_queue = await dataset_manager.subscribe()
    try:
        # Send initial state immediately on connect.
        await websocket.send_json(
            {
                "event": "dataset_snapshot",
                "data": await dataset_manager.get_state(),
            }
        )
        while True:
            message = await subscriber_queue.get()
            await websocket.send_json(message)
    except WebSocketDisconnect:
        log.info("WebSocket client disconnected from dataset updates")
    finally:
        await dataset_manager.unsubscribe(subscriber_queue)


# Asyncio endpoint
@router.post("/predict_solubility_asyncio")
async def predict_solubility_asyncio(file: UploadFile = File(...)):
    """
    Accepts CSV file upload and triggers async solubility predictions using asyncio.
    """
    log.info(f"Received file: {file.filename}")

    try:
        contents = await file.read()
        filename = file.filename or ""
        if not filename.endswith(".csv"):
            raise HTTPException(status_code=400, detail="Only CSV files allowed")

        df, dataset = parse_and_validate_csv(contents)

        log.info("Starting solubility prediction task (asyncio)...")

        await operate_and_update(dataset, use_multiprocessing=False)

        log.info(f"Processed {len(dataset)} predictions (asyncio)")
        df_updated = pd.DataFrame([row.model_dump() for row in dataset])
        output = io.StringIO()
        df_updated.to_csv(output, index=False)
        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={
                "Content-Disposition": "attachment; filename=updated_solubility_asyncio.csv"
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Unexpected error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


# Multiprocessing endpoint
@router.post("/predict_solubility_multiprocessing")
async def predict_solubility_multiprocessing(file: UploadFile = File(...)):
    """
    Accepts CSV file upload and triggers solubility predictions using multiprocessing.
    """
    log.info(f"Received file: {file.filename}")
    try:
        contents = await file.read()
        filename = file.filename or ""
        if not filename.endswith(".csv"):
            raise HTTPException(status_code=400, detail="Only CSV files allowed")
        df, dataset = parse_and_validate_csv(contents)

        log.info(f"Processing {len(df)} rows from uploaded CSV")
        log.info("Starting solubility prediction task (multiprocessing)...")

        await operate_and_update(dataset, use_multiprocessing=True)

        log.info(f"Processed {len(dataset)} predictions (multiprocessing)")

        df_updated = pd.DataFrame([row.model_dump() for row in dataset])
        output = io.StringIO()
        df_updated.to_csv(output, index=False)
        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={
                "Content-Disposition": "attachment; filename=updated_solubility_multiprocessing.csv"
            },
        )
    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Unexpected error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")
