import asyncio
import random
import logging
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
from .models import MoleculeRow, SolubilityEnum
from typing import List, Tuple

# Configuration constants
IO_DELAY_MIN = 0.01  # Minimum I/O delay in seconds
IO_DELAY_MAX = 0.1   # Maximum I/O delay in seconds
MELTING_POINT_MIN = 50.0
MELTING_POINT_MAX = 250.0

log = logging.getLogger(__name__)


def _calculate_solubility(mol_log_p: float) -> Tuple[str, float]:
    """
    Core prediction logic shared by all prediction strategies.
    
    Args:
        mol_log_p: Molecular LogP value
        
    Returns:
        Tuple of (classification, logS_value)
        - classification: "Good", "Medium", or "Bad"
        - logS_value: Calculated solubility score
    """
    melting_point = random.uniform(MELTING_POINT_MIN, MELTING_POINT_MAX)
    logS = 0.5 - 0.01 * (melting_point - 25) - mol_log_p
    
    if logS < -1:
        classification = "Bad"
    elif logS < 0.5:
        classification = "Medium"
    else:
        classification = "Good"
    
    return classification, logS


def predict_solubility_sync(row_dict: dict) -> dict:
    """
    Synchronous prediction function for multiprocessing.
    
    This function must be picklable for use with ProcessPoolExecutor.
    
    Args:
        row_dict: Dictionary containing molecule data with 'mol_log_p' key
        
    Returns:
        Dictionary with added 'predicted_solubility' key
    """
    try:
        result, _ = _calculate_solubility(row_dict['mol_log_p'])
        row_dict['predicted_solubility'] = result
        return row_dict
    except KeyError as e:
        log.error(f"Missing required field in row_dict: {e}")
        row_dict['predicted_solubility'] = "Bad"
        return row_dict
    except Exception as e:
        log.error(f"Error in predict_solubility_sync: {e}")
        row_dict['predicted_solubility'] = "Bad"
        return row_dict


async def predict_solubility(row: MoleculeRow) -> MoleculeRow:
    """
    Async prediction function for I/O-bound tasks.
    
    Args:
        row: MoleculeRow object
        simulate_io: If True, simulates I/O delay (for async/I/O-bound tasks)
        
    Returns:
        The row with predicted_solubility field populated
    """
    try:
        await asyncio.sleep(random.uniform(IO_DELAY_MIN, IO_DELAY_MAX))
        
        result, _ = _calculate_solubility(row.mol_log_p)
        row.predicted_solubility = SolubilityEnum(result)
        return row
    except Exception as e:
        log.error(f"Error in predict_solubility: {e}")
        row.predicted_solubility = SolubilityEnum.BAD
        return row


async def run_predictions(dataset: List[MoleculeRow], use_multiprocessing: bool = False):
    """
    Run predictions on entire dataset with multiple strategies.
    
    Args:
        dataset: List of MoleculeRow objects to predict
        use_multiprocessing: If True, uses ProcessPoolExecutor for CPU-bound tasks
                           If False, uses asyncio for I/O-bound tasks
    
    Strategies:
        - I/O-bound (use_multiprocessing=False): Uses asyncio for concurrent API calls, DB queries
        - CPU-bound (use_multiprocessing=True): Uses multiprocessing for ML inference, heavy computation
        
    Raises:
        Exception: If prediction fails for the entire dataset
    """
    try:
        if use_multiprocessing:
            # Strategy 1: CPU-intensive tasks using multiprocessing
            # Distributes work across all CPU cores in separate processes
            num_workers = multiprocessing.cpu_count()
            log.info(f"Using multiprocessing with {num_workers} workers")
            
            # Convert to dicts for serialization (Pydantic models aren't picklable)
            row_dicts = [row.model_dump() for row in dataset]
            
            # Run in separate processes using ProcessPoolExecutor
            loop = asyncio.get_event_loop()
            with ProcessPoolExecutor(max_workers=num_workers) as executor:
                # executor.map distributes work across processes
                results = await loop.run_in_executor(
                    None,
                    lambda: list(executor.map(predict_solubility_sync, row_dicts))
                )
            
            # Update original dataset with predictions
            for i, result_dict in enumerate(results):
                dataset[i].predicted_solubility = SolubilityEnum(result_dict['predicted_solubility'])
        
        else:
            # Strategy 2: I/O-bound tasks using asyncio
            # Runs tasks concurrently in single process
            log.info(f"Using asyncio for {len(dataset)} predictions")
            tasks = [predict_solubility(row) for row in dataset]
            await asyncio.gather(*tasks)
            
    except Exception as e:
        log.error(f"Error in run_predictions: {e}")
        raise

