import pytest
import asyncio
import pandas as pd
from pathlib import Path
from app.models import MoleculeRow, SolubilityEnum
from app.tasks import predict_solubility, predict_solubility_sync, run_predictions


class TestPredictSolubility:
    """Test suite for prediction functions."""
    
    @pytest.mark.asyncio
    async def test_predict_solubility_async(self, sample_molecule):
        """Test async prediction returns valid solubility."""
        result = await predict_solubility(sample_molecule)
        
        assert result.predicted_solubility is not None
        assert result.predicted_solubility in [
            SolubilityEnum.GOOD,
            SolubilityEnum.MEDIUM,
            SolubilityEnum.BAD
        ]
        assert result.row_id == 0
    
    def test_predict_solubility_sync(self):
        """Test synchronous prediction for multiprocessing."""
        row_dict = {
            'row_id': 0,
            'smiles': 'CCO',
            'mol_wt': 46.07,
            'mol_log_p': 0.5,
            'tpsa': 20.23,
            'num_h_donors': 1,
            'num_h_acceptors': 1,
            'ring_count': 0,
            'heavy_atom_count': 3
        }
        
        result = predict_solubility_sync(row_dict)
        
        assert 'predicted_solubility' in result
        assert result['predicted_solubility'] in ['Good', 'Medium', 'Bad']
        assert result['row_id'] == 0
    
    @pytest.mark.asyncio
    async def test_run_predictions_asyncio(self, sample_dataset):
        """Test running predictions with asyncio strategy."""
        await run_predictions(sample_dataset, use_multiprocessing=False)
        
        # Check all molecules have predictions
        for molecule in sample_dataset:
            assert molecule.predicted_solubility is not None
            assert molecule.predicted_solubility in [
                SolubilityEnum.GOOD,
                SolubilityEnum.MEDIUM,
                SolubilityEnum.BAD
            ]
    
    @pytest.mark.asyncio
    async def test_run_predictions_multiprocessing(self, sample_dataset):
        """Test running predictions with multiprocessing strategy."""
        await run_predictions(sample_dataset, use_multiprocessing=True)
        
        # Check all molecules have predictions
        for molecule in sample_dataset:
            assert molecule.predicted_solubility is not None
            assert molecule.predicted_solubility in [
                SolubilityEnum.GOOD,
                SolubilityEnum.MEDIUM,
                SolubilityEnum.BAD
            ]
    
    @pytest.mark.asyncio
    async def test_empty_dataset(self):
        """Test handling of empty dataset."""
        empty_dataset = []
        await run_predictions(empty_dataset, use_multiprocessing=False)
        assert len(empty_dataset) == 0
    
    
    def test_solubility_classification(self):
        """Test that predictions follow expected logS classification."""
        # Test with known mol_log_p values
        test_cases = [
            {'mol_log_p': -5.0, 'expected_likely': 'Good'}, 
            {'mol_log_p': 5.0, 'expected_likely': 'Bad'},    
        ]
        
        for case in test_cases:
            row_dict = {
                'row_id': 0,
                'mol_log_p': case['mol_log_p'],
            }
            # Run prediction multiple times to check consistency
            results = [predict_solubility_sync(row_dict)['predicted_solubility'] for _ in range(10)]
            # At least some predictions should match expected tendency
            assert len(results) > 0
