import type { MoleculeRow } from "../types";

interface Props {
  rows: MoleculeRow[];
  showPredictions?: boolean;
}

export default function ResultsTable({ rows, showPredictions = false }: Props) {
  return (
    <div style={{ overflowX: "auto", marginTop: "20px" }}>
      <table style={{ 
        width: "100%", 
        borderCollapse: "collapse",
        border: "1px solid #ddd"
      }}>
        <thead>
          <tr style={{ backgroundColor: "#f2f2f2" }}>
            <th style={tableHeaderStyle}>ID</th>
            <th style={tableHeaderStyle}>SMILES</th>
            <th style={tableHeaderStyle}>Mol Wt</th>
            <th style={tableHeaderStyle}>LogP</th>
            <th style={tableHeaderStyle}>TPSA</th>
            <th style={tableHeaderStyle}>H Donors</th>
            <th style={tableHeaderStyle}>H Acceptors</th>
            <th style={tableHeaderStyle}>Rings</th>
            <th style={tableHeaderStyle}>Heavy Atoms</th>
            {showPredictions && <th style={tableHeaderStyle}>Predicted Solubility</th>}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.rowId} style={{ borderBottom: "1px solid #ddd" }}>
              <td style={tableCellStyle}>{row.rowId}</td>
              <td style={{...tableCellStyle, maxWidth: "300px", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap"}}>
                {row.smiles}
              </td>
              <td style={tableCellStyle}>{row.molWt.toFixed(2)}</td>
              <td style={tableCellStyle}>{row.molLogP.toFixed(2)}</td>
              <td style={tableCellStyle}>{row.tpsa.toFixed(2)}</td>
              <td style={tableCellStyle}>{row.numHDonors}</td>
              <td style={tableCellStyle}>{row.numHAcceptors}</td>
              <td style={tableCellStyle}>{row.ringCount}</td>
              <td style={tableCellStyle}>{row.heavyAtomCount}</td>
              {showPredictions && (
                <td style={tableCellStyle}>
                  {row.predictedSolubility ? (
                    <span style={{
                      padding: "4px 8px",
                      borderRadius: "4px",
                      backgroundColor: getSolubilityColor(row.predictedSolubility),
                      color: "white",
                      fontWeight: "bold"
                    }}>
                      {row.predictedSolubility}
                    </span>
                  ) : (
                    <span>⏳ Pending</span>
                  )}
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const tableHeaderStyle: React.CSSProperties = {
  padding: "12px",
  textAlign: "left",
  borderBottom: "2px solid #ddd",
  fontWeight: "bold",
  fontSize: "14px"
};

const tableCellStyle: React.CSSProperties = {
  padding: "10px",
  textAlign: "left",
  fontSize: "13px"
};

function getSolubilityColor(solubility: string): string {
  switch (solubility) {
    case "Good":
      return "#28a745";
    case "Medium":
      return "#ffc107";
    case "Bad":
      return "#dc3545";
    default:
      return "#6c757d";
  }
}