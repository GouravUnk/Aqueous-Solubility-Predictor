import asyncio

import pytest

from app.dataset_manager import DatasetManager, dataset_manager, dataset_watch_loop
from app.models import MoleculeRow, SolubilityEnum


def _row(i: int = 0) -> MoleculeRow:
    return MoleculeRow(
        row_id=i,
        smiles="CCO",
        molwt=46.07,
        mollogp=0.5,
        tpsa=20.23,
        numhdonors=1,
        numhacceptors=1,
        ringcount=0,
        heavyatomcount=3,
        fractioncsp3=0.33,
        numrotatablebonds=0,
        predictedsolubility=SolubilityEnum.GOOD,
    )


@pytest.mark.asyncio
async def test_set_dataset_updates_state():
    manager = DatasetManager()
    rows = [_row(0), _row(1)]

    await manager.set_dataset(rows)
    state = await manager.get_state()

    assert state["version"] == 1
    assert state["count"] == 2
    assert isinstance(state["updated_at"], str)
    assert len(state["dataset"]) == 2


@pytest.mark.asyncio
async def test_wait_for_update_timeout_returns_false():
    manager = DatasetManager()

    has_update = await manager.wait_for_update(timeout=0.01)

    assert has_update is False


@pytest.mark.asyncio
async def test_subscribe_notify_and_unsubscribe():
    manager = DatasetManager()
    queue = await manager.subscribe()

    await manager.set_dataset([_row(0)])
    await manager.notify_subscribers()

    message = await asyncio.wait_for(queue.get(), timeout=1.0)
    assert message["event"] == "dataset_updated"
    assert message["data"]["count"] == 1

    await manager.unsubscribe(queue)
    assert queue not in manager._subscribers


@pytest.mark.asyncio
async def test_notify_overwrites_slow_subscriber_queue():
    manager = DatasetManager()
    queue = await manager.subscribe()

    await manager.set_dataset([_row(0)])
    await manager.notify_subscribers()

    await manager.set_dataset([_row(0), _row(1)])
    await manager.notify_subscribers()

    message = await asyncio.wait_for(queue.get(), timeout=1.0)
    assert message["data"]["count"] == 2


@pytest.mark.asyncio
async def test_dataset_watch_loop_emits_update():
    # Reset shared singleton used by watch loop.
    dataset_manager._dataset = []
    dataset_manager._version = 0
    dataset_manager._updated_at = None
    dataset_manager._update_event = asyncio.Event()
    dataset_manager._subscribers = set()

    queue = await dataset_manager.subscribe()
    stop_event = asyncio.Event()
    loop_task = asyncio.create_task(dataset_watch_loop(stop_event))

    try:
        await dataset_manager.set_dataset([_row(0)])
        message = await asyncio.wait_for(queue.get(), timeout=2.0)
        assert message["event"] == "dataset_updated"
        assert message["data"]["count"] == 1
        assert message["data"]["version"] >= 1
    finally:
        stop_event.set()
        loop_task.cancel()
        try:
            await loop_task
        except asyncio.CancelledError:
            pass
        await dataset_manager.unsubscribe(queue)
