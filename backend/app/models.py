from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class SolubilityEnum(str, Enum):
    BAD = "Bad"
    MEDIUM = "Medium"
    GOOD = "Good"


class MoleculeRow(BaseModel):
    row_id: int
    smiles: str
    mol_wt: float = Field(alias="molwt")
    mol_log_p: float = Field(alias="mollogp")
    tpsa: float
    num_h_donors: int = Field(alias="numhdonors")
    num_h_acceptors: int = Field(alias="numhacceptors")
    ring_count: int = Field(alias="ringcount")
    heavy_atom_count: int = Field(alias="heavyatomcount")
    fraction_csp3: float = Field(alias="fractioncsp3")
    num_rotatable_bonds: int = Field(alias="numrotatablebonds")
    predicted_solubility: Optional[SolubilityEnum] = Field(
        default=None, alias="predictedsolubility"
    )

    class Config:
        populate_by_name = True  # Allows using either the field name or alias
