import os
import joblib
import numpy as np
from sklearn.linear_model import LinearRegression
from azure.storage.blob import BlobServiceClient

def train_and_upload():
    # Toy training set
    # X: [length, exclam, positive_count, negative_count]
    X = np.array([
        [20, 1, 2, 0],
        [200, 0, 0, 2],
        [50, 2, 3, 0],
        [120, 0, 0, 3],
        [30, 0, 1, 0],
    ], dtype=float)
    y = np.array([0.8, -0.7, 1.0, -1.2, 0.2], dtype=float)

    model = LinearRegression().fit(X, y)

    os.makedirs("artifacts", exist_ok=True)
    local_path = "artifacts/model.pkl"
    joblib.dump(model, local_path)

    conn = os.getenv("AZURE_STORAGE_CONNECTION_STRING", "")
    container = os.getenv("MODEL_BLOB_CONTAINER", "models")
    blob_path = os.getenv("MODEL_BLOB_PATH", "models/model.pkl")

    if conn:
        bsc = BlobServiceClient.from_connection_string(conn)
        cc = bsc.get_container_client(container)
        try:
            cc.create_container()
        except Exception:
            pass
        blob = cc.get_blob_client(blob_path)
        with open(local_path, "rb") as f:
            blob.upload_blob(f, overwrite=True)
        print(f"Uploaded model to blob: {container}/{blob_path}")
    else:
        print("AZURE_STORAGE_CONNECTION_STRING not set; model saved locally:", local_path)

if __name__ == "__main__":
    train_and_upload()
