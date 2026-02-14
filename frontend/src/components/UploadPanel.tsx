import { useState } from "react";
import type { ChangeEvent } from "react";
import type { MoleculeRow } from "../types";

interface Props {
    onUpload: (data: MoleculeRow[], file: File) => void;
}

export default function UploadPanel({ onUpload }: Props) {
    const [fileName, setFileName] = useState<string>("");

    const parseCSV = (text: string): MoleculeRow[] => {
        const lines = text.trim().split("\n");
        const headers = lines[0].split(",").map(h => h.trim());
        // Map ChEMBL headers to backend-required headers
        const headerMap: Record<string, string> = {
            "MolWt": "mol_wt",
            "MolLogP": "mol_log_p",
            "TPSA": "tpsa",
            "NumHDonors": "num_h_donors",
            "NumHAcceptors": "num_h_acceptors",
            "RingCount": "ring_count",
            "HeavyAtomCount": "heavy_atom_count",
            "smiles": "smiles"
        };
        // Build normalized header array
        const normalizedHeaders = headers.map(h => headerMap[h] || h);
        const data: MoleculeRow[] = [];
        for (let i = 1; i < lines.length; i++) {
            const values = lines[i].split(",");
            // Map CSV columns to MoleculeRow using normalized headers
            const get = (col: string) => values[normalizedHeaders.indexOf(col)] || "";
            const row: MoleculeRow = {
                rowId: i - 1,
                smiles: get("smiles"),
                molWt: parseFloat(get("mol_wt") || "0"),
                molLogP: parseFloat(get("mol_log_p") || "0"),
                tpsa: parseFloat(get("tpsa") || "0"),
                numHDonors: parseInt(get("num_h_donors") || "0"),
                numHAcceptors: parseInt(get("num_h_acceptors") || "0"),
                ringCount: parseInt(get("ring_count") || "0"),
                heavyAtomCount: parseInt(get("heavy_atom_count") || "0"),
            };
            data.push(row);
        }
        return data;
    };

    const handleFileChange = async (e: ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (!file) return;

        setFileName(file.name);

        const text = await file.text();
        const parsedData = parseCSV(text);

        onUpload(parsedData, file);
    };

    return (
        <div style={{
            padding: "20px",
            border: "2px dashed #ccc",
            borderRadius: "8px",
            textAlign: "center",
            backgroundColor: "#f9f9f9"
        }}>
            <h3>Upload CSV File</h3>
            <input
                type="file"
                accept=".csv"
                onChange={handleFileChange}
                style={{ display: "none" }}
                id="csv-upload"
            />
            <label
                htmlFor="csv-upload"
                style={{
                    padding: "10px 20px",
                    backgroundColor: "#007bff",
                    color: "white",
                    borderRadius: "4px",
                    cursor: "pointer",
                    display: "inline-block"
                }}
            >
                Choose CSV File
            </label>
            {fileName && (
                <p style={{ marginTop: "10px", color: "#333" }}>
                    Selected: <strong>{fileName}</strong>
                </p>
            )}
        </div>
    );
}