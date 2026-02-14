import { useEffect, useRef, useState } from "react";
import { connectDatasetUpdates, runPredictionAsync, runPredictionSync } from "./api";
import UploadPanel from "./components/UploadPanel.tsx";
import ResultsTable from "./components/ResultsTable.tsx";
import StatusBar from "./components/StatusBar.tsx";
import type { BackendMoleculeRow, ConnectionStatus, MoleculeRow } from "./types";
import "./App.css";

export default function App() {
  const [data, setData] = useState<MoleculeRow[]>([]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [showResults, setShowResults] = useState(false);
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const [connectionStatus, setConnectionStatus] = useState<ConnectionStatus>("connecting");
  const [lastUpdatedAt, setLastUpdatedAt] = useState<string | null>(null);
  const socketRef = useRef<WebSocket | null>(null);
  const reconnectRef = useRef<number | null>(null);
  const reconnectAttemptsRef = useRef(0);

  const mapBackendRow = (row: BackendMoleculeRow): MoleculeRow => ({
    rowId: row.row_id,
    smiles: row.smiles,
    molWt: Number(row.mol_wt),
    molLogP: Number(row.mol_log_p),
    tpsa: Number(row.tpsa),
    numHDonors: Number(row.num_h_donors),
    numHAcceptors: Number(row.num_h_acceptors),
    ringCount: Number(row.ring_count),
    heavyAtomCount: Number(row.heavy_atom_count),
    predictedSolubility: row.predicted_solubility ?? undefined,
  });

  useEffect(() => {
    let active = true;

    const scheduleReconnect = () => {
      if (!active) return;
      const delayMs = Math.min(1000 * (2 ** reconnectAttemptsRef.current), 10000);
      reconnectAttemptsRef.current += 1;
      reconnectRef.current = window.setTimeout(connect, delayMs);
    };

    const connect = () => {
      if (!active) return;
      setConnectionStatus("connecting");

      socketRef.current = connectDatasetUpdates({
        onOpen: () => {
          if (!active) return;
          reconnectAttemptsRef.current = 0;
          setConnectionStatus("open");
        },
        onClose: () => {
          if (!active) return;
          setConnectionStatus("closed");
          scheduleReconnect();
        },
        onError: () => {
          if (!active) return;
          setConnectionStatus("error");
        },
        onMessage: ({ data: datasetState }) => {
          if (!active) return;
          setData(datasetState.dataset.map(mapBackendRow));
          setShowResults(datasetState.count > 0);
          setLastUpdatedAt(datasetState.updated_at);
        },
      });
    };

    connect();

    return () => {
      active = false;
      if (reconnectRef.current !== null) {
        window.clearTimeout(reconnectRef.current);
      }
      socketRef.current?.close();
    };
  }, []);

  const handleFileUpload = (uploadedData: MoleculeRow[], file: File) => {
    setData(uploadedData);
    setUploadedFile(file);
    setShowResults(false);
  };

  const handleRunPrediction = async (mode: "sync" | "async") => {
    if (!uploadedFile) return;
    setIsProcessing(true);
    try {
      const blob = mode === "async"
        ? await runPredictionAsync(uploadedFile)
        : await runPredictionSync(uploadedFile);
      const text = await blob.text();
      setData(parseCSVResults(text));
      setShowResults(true);
    } catch (error) {
      console.error("Prediction failed:", error);
      alert("Failed to run prediction. Please try again.");
    } finally {
      setIsProcessing(false);
    }
  };

  // Always use backend-required column names for upload and parsing
  const parseCSVResults = (text: string): MoleculeRow[] => {
    const lines = text.trim().split("\n");
    const headers = lines[0].split(",").map(h => h.trim().toLowerCase());
    const getVal = (vals: string[], col: string) => vals[headers.indexOf(col)] || "";

    return lines.slice(1).map((line, i) => {
      const vals = line.split(",");
      return {
        rowId: parseInt(getVal(vals, "row_id") || String(i)),
        smiles: getVal(vals, "smiles"),
        molWt: parseFloat(getVal(vals, "mol_wt") || "0"),
        molLogP: parseFloat(getVal(vals, "mol_log_p") || "0"),
        tpsa: parseFloat(getVal(vals, "tpsa") || "0"),
        numHDonors: parseInt(getVal(vals, "num_h_donors") || "0"),
        numHAcceptors: parseInt(getVal(vals, "num_h_acceptors") || "0"),
        ringCount: parseInt(getVal(vals, "ring_count") || "0"),
        heavyAtomCount: parseInt(getVal(vals, "heavy_atom_count") || "0"),
        predictedSolubility: getVal(vals, "predicted_solubility") as any || undefined,
      };
    });
  };

  const handleDownload = () => {
    if (data.length === 0) return;

    // Convert data to CSV format with backend-required headers
    const headers = [
      "row_id",
      "smiles",
      "mol_wt",
      "mol_log_p",
      "tpsa",
      "num_h_donors",
      "num_h_acceptors",
      "ring_count",
      "heavy_atom_count",
      "predicted_solubility"
    ];
    const rows = data.map(row => [
      row.rowId,
      row.smiles,
      row.molWt,
      row.molLogP,
      row.tpsa,
      row.numHDonors,
      row.numHAcceptors,
      row.ringCount,
      row.heavyAtomCount,
      row.predictedSolubility ?? ""
    ].join(","));
    const csv = [headers.join(","), ...rows].join("\n");

    // Create and trigger download
    const blob = new Blob([csv], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = Object.assign(document.createElement("a"), {
      href: url,
      download: "solubility_results.csv"
    });
    a.click();
    URL.revokeObjectURL(url);
  };

  const processed = showResults ? data.filter(r => r.predictedSolubility).length : 0;
  const btnStyle = (color: string, disabled = false) => ({
    padding: "12px 24px",
    fontSize: "16px",
    backgroundColor: color,
    color: "white",
    border: "none",
    borderRadius: "4px",
    cursor: disabled ? "not-allowed" : "pointer",
    opacity: disabled ? 0.6 : 1
  });

  return (
    <div style={{ padding: "20px", maxWidth: "1600px", margin: "0 auto" }}>
      <h1>Solubility Prediction Tool</h1>
      <p style={{ color: "#666", marginBottom: "30px" }}>
        Upload a CSV file with molecular data to predict solubility
      </p>
      <p style={{ color: "#444", marginBottom: "16px" }}>
        Live updates: <strong>{connectionStatus}</strong>
        {lastUpdatedAt && ` | Last update: ${new Date(lastUpdatedAt).toLocaleString()}`}
      </p>

      <UploadPanel onUpload={handleFileUpload} />

      <div style={{ margin: "1rem 0" }}>
        <button
          onClick={() => handleRunPrediction("sync")}
          disabled={isProcessing || !uploadedFile}
          style={btnStyle("#007bff", isProcessing || !uploadedFile)}
        >
          Run Solubility Prediction Sync
        </button>
        <button
          onClick={() => handleRunPrediction("async")}
          disabled={isProcessing || !uploadedFile}
          style={btnStyle("#2563eb", isProcessing || !uploadedFile)}
        >
          Run Solubility Prediction Async
        </button>
      </div>

      {data.length > 0 && !showResults && (
        <div style={{ marginTop: "30px" }}>
          <h2>Uploaded Data Preview (First 100 rows)</h2>
          <p style={{ color: "#666" }}>
            Total rows: {data.length}
          </p>
          <ResultsTable rows={data.slice(0, 100)} />
        </div>
      )}

      {showResults && (
        <div style={{ marginTop: "30px" }}>
          <h2>Prediction Results</h2>
          <StatusBar processed={processed} total={data.length} />
          <ResultsTable rows={data.slice(0, 100)} showPredictions={true} />

          <div style={{ marginTop: "20px" }}>
            <button onClick={handleDownload} style={btnStyle("#28a745")}>
              Download Results CSV
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
