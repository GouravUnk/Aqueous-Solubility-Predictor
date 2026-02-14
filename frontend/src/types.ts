export type SolubilityEnum = "Good" | "Medium" | "Bad";

export interface MoleculeRow {
    rowId: number;
    smiles: string;
    molWt: number;
    molLogP: number;
    tpsa: number;
    numHDonors: number;
    numHAcceptors: number;
    ringCount: number;
    heavyAtomCount: number;
    predictedSolubility?: SolubilityEnum;
}

export type ConnectionStatus = "connecting" | "open" | "closed" | "error";

export interface BackendMoleculeRow {
    row_id: number;
    smiles: string;
    mol_wt: number;
    mol_log_p: number;
    tpsa: number;
    num_h_donors: number;
    num_h_acceptors: number;
    ring_count: number;
    heavy_atom_count: number;
    fraction_csp3?: number;
    num_rotatable_bonds?: number;
    predicted_solubility?: SolubilityEnum | null;
}

export interface DatasetState {
    version: number;
    updated_at: string | null;
    count: number;
    dataset: BackendMoleculeRow[];
}

export interface DatasetSocketMessage {
    event: "dataset_snapshot" | "dataset_updated";
    data: DatasetState;
}
