from io import BytesIO

import pandas as pd


class TestAPIEndpoints:
    """Test suite for current API endpoints."""

    def test_get_dataset_empty(self, client):
        response = client.get("/dataset")
        assert response.status_code == 200

        payload = response.json()
        assert payload["version"] == 0
        assert payload["count"] == 0
        assert payload["dataset"] == []

    def test_predict_solubility_asyncio_upload(self, client, sample_csv):
        files = {"file": ("test.csv", sample_csv, "text/csv")}
        response = client.post("/predict_solubility_asyncio", files=files)

        assert response.status_code == 200
        assert response.headers["content-type"] == "text/csv; charset=utf-8"

        csv_content = response.content.decode("utf-8")
        lines = csv_content.strip().split("\n")
        headers = lines[0].split(",")

        assert "predicted_solubility" in headers
        assert len(lines) > 1

    def test_predict_solubility_multiprocessing_upload(self, client, sample_csv):
        files = {"file": ("test.csv", sample_csv, "text/csv")}
        response = client.post("/predict_solubility_multiprocessing", files=files)

        assert response.status_code == 200
        assert response.headers["content-type"] == "text/csv; charset=utf-8"

        csv_content = response.content.decode("utf-8")
        df = pd.read_csv(BytesIO(csv_content.encode()))

        assert "predicted_solubility" in df.columns
        assert df["predicted_solubility"].notna().all()
        assert df["predicted_solubility"].isin(["Good", "Medium", "Bad"]).all()

    def test_predict_solubility_asyncio_no_file(self, client):
        response = client.post("/predict_solubility_asyncio")
        assert response.status_code == 422

    def test_predict_solubility_multiprocessing_no_file(self, client):
        response = client.post("/predict_solubility_multiprocessing")
        assert response.status_code == 422

    def test_get_dataset_after_prediction(self, client, sample_csv):
        files = {"file": ("test.csv", sample_csv, "text/csv")}
        predict_response = client.post("/predict_solubility_asyncio", files=files)
        assert predict_response.status_code == 200

        response = client.get("/dataset")
        assert response.status_code == 200

        payload = response.json()
        assert payload["version"] == 1
        assert payload["count"] > 0
        assert isinstance(payload["updated_at"], str)

        first_result = payload["dataset"][0]
        assert "row_id" in first_result
        assert "smiles" in first_result
        assert "mol_log_p" in first_result
        assert first_result["predicted_solubility"] in ["Good", "Medium", "Bad"]

    def test_csv_column_mapping(self, client):
        data_upper = {
            "SMILES": ["CCO"],
            "MolWt": [46.07],
            "MolLogP": [-0.07],
            "TPSA": [20.23],
            "NumHDonors": [1],
            "NumHAcceptors": [1],
            "RingCount": [0],
            "HeavyAtomCount": [3],
            "FractionCSP3": [0.33],
            "NumRotatableBonds": [0],
        }
        df = pd.DataFrame(data_upper)
        csv_buffer = BytesIO()
        df.to_csv(csv_buffer, index=False)
        csv_buffer.seek(0)

        files = {"file": ("test_upper.csv", csv_buffer, "text/csv")}
        response = client.post("/predict_solubility_asyncio", files=files)

        assert response.status_code == 200

        csv_content = response.content.decode("utf-8")
        df_result = pd.read_csv(BytesIO(csv_content.encode()))
        assert df_result["predicted_solubility"].notna().all()

    def test_dataset_websocket_snapshot_and_update(self, client, sample_csv):
        with client.websocket_connect("/ws/dataset-updates") as websocket:
            snapshot = websocket.receive_json()
            assert snapshot["event"] == "dataset_snapshot"
            assert "version" in snapshot["data"]
            assert "dataset" in snapshot["data"]

            files = {"file": ("test.csv", sample_csv, "text/csv")}
            predict_response = client.post("/predict_solubility_asyncio", files=files)
            assert predict_response.status_code == 200

            update = websocket.receive_json()
            assert update["event"] == "dataset_updated"
            assert update["data"]["count"] > 0
            assert update["data"]["version"] >= 1
