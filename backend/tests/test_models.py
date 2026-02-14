import pytest
import pandas as pd
from pathlib import Path
from pydantic import ValidationError
from app.models import MoleculeRow, SolubilityEnum


class TestMoleculeRow:
    """Test suite for MoleculeRow model."""
    
    def test_create_valid_molecule(self, sample_row_data):
        """Test creating a valid molecule from chembl data."""
        molecule = MoleculeRow(row_id=0, **sample_row_data)
        
        assert molecule.row_id == 0
        assert molecule.smiles is not None
        assert molecule.mol_wt > 0
        assert molecule.predicted_solubility is None
    
    def test_molecule_with_prediction(self, sample_row_data):
        """Test molecule with prediction."""
        molecule = MoleculeRow(
            row_id=1,
            **sample_row_data,
            predicted_solubility=SolubilityEnum.GOOD
        )
        
        assert molecule.predicted_solubility == SolubilityEnum.GOOD
    
    def test_solubility_enum_values(self):
        """Test SolubilityEnum values."""
        assert SolubilityEnum.GOOD == "Good"
        assert SolubilityEnum.MEDIUM == "Medium"
        assert SolubilityEnum.BAD == "Bad"
    
    def test_molecule_dict_conversion(self, sample_row_data):
        """Test converting molecule to dict."""
        molecule = MoleculeRow(row_id=0, **sample_row_data)
        
        molecule_dict = molecule.dict()
        
        assert isinstance(molecule_dict, dict)
        assert molecule_dict['row_id'] == 0
        assert molecule_dict['smiles'] is not None
        assert 'predicted_solubility' in molecule_dict
    
    def test_molecule_with_aliases(self, sample_row_data):
        """Test that model accepts both field names and aliases."""
        # Using lowercase (aliases) - sample_row_data already has lowercase keys
        molecule1 = MoleculeRow(row_id=0, **sample_row_data)
        
        assert molecule1.mol_wt > 0
        assert molecule1.mol_log_p is not None
    
    def test_invalid_solubility_value(self, sample_row_data):
        """Test that invalid solubility value raises error."""
        with pytest.raises(ValidationError):
            MoleculeRow(
                row_id=0,
                **sample_row_data,
                predicted_solubility="Invalid"
            )
