from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging
from app.api import router
import asyncio
from contextlib import asynccontextmanager
from app.dataset_manager import dataset_watch_loop

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.dataset_stop_event = asyncio.Event()
    app.state.dataset_loop_task = asyncio.create_task(
        dataset_watch_loop(app.state.dataset_stop_event)
    )
    logger.info("Background dataset watch loop initialized")
    try:
        yield
    finally:
        stop_event = getattr(app.state, "dataset_stop_event", None)
        loop_task = getattr(app.state, "dataset_loop_task", None)

        if stop_event is not None:
            stop_event.set()
        if loop_task is not None:
            loop_task.cancel()
            try:
                await loop_task
            except asyncio.CancelledError:
                pass
        logger.info("Background dataset watch loop shutdown complete")


app = FastAPI(title="Solubility Predictor API", lifespan=lifespan)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(router)
