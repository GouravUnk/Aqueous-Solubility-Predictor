import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, List

from .models import MoleculeRow

log = logging.getLogger(__name__)


class DatasetManager:
    def __init__(self) -> None:
        self._dataset: List[MoleculeRow] = []
        self._version: int = 0
        self._updated_at: str | None = None
        self._update_event = asyncio.Event()
        self._lock = asyncio.Lock()
        self._subscribers: set[asyncio.Queue] = set()

    async def get_dataset(self) -> List[Dict]:
        async with self._lock:
            return [row.model_dump() for row in self._dataset]

    async def get_state(self) -> Dict:
        async with self._lock:
            return {
                "version": self._version,
                "updated_at": self._updated_at,
                "count": len(self._dataset),
                "dataset": [row.model_dump() for row in self._dataset],
            }

    async def set_dataset(self, dataset: List[MoleculeRow]) -> None:
        async with self._lock:
            self._dataset = list(dataset)
            self._version += 1
            self._updated_at = datetime.now(timezone.utc).isoformat()
            log.info(
                "Dataset updated: version=%s rows=%s",
                self._version,
                len(self._dataset),
            )
            self._update_event.set()

    async def wait_for_update(self, timeout: float = 1.0) -> bool:
        try:
            await asyncio.wait_for(self._update_event.wait(), timeout=timeout)
            return True
        except asyncio.TimeoutError:
            return False

    async def clear_update_event(self) -> None:
        self._update_event.clear()

    async def subscribe(self) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=1)
        self._subscribers.add(queue)
        log.info("Subscriber connected: %s total", len(self._subscribers))
        return queue

    async def unsubscribe(self, queue: asyncio.Queue) -> None:
        self._subscribers.discard(queue)
        log.info("Subscriber disconnected: %s total", len(self._subscribers))

    async def notify_subscribers(self) -> None:
        payload = {
            "event": "dataset_updated",
            "data": await self.get_state(),
        }
        for queue in list(self._subscribers):
            if queue.full():
                try:
                    queue.get_nowait()
                except asyncio.QueueEmpty:
                    pass
            try:
                queue.put_nowait(payload)
            except asyncio.QueueFull:
                log.warning("Dropping update for a slow subscriber queue")


dataset_manager = DatasetManager()


async def dataset_watch_loop(stop_event: asyncio.Event) -> None:
    """
    Background loop:
    - Wait for update events
    - On update, fetch latest dataset and notify subscribers
    - Otherwise sleep briefly and poll again
    """
    log.info("Dataset watch loop started")
    try:
        while not stop_event.is_set():
            has_update = await dataset_manager.wait_for_update(timeout=0.5)
            if has_update:
                await dataset_manager.notify_subscribers()
                await dataset_manager.clear_update_event()
            else:
                await asyncio.sleep(0.25)
    except asyncio.CancelledError:
        log.info("Dataset watch loop cancelled")
        raise
    finally:
        log.info("Dataset watch loop stopped")
