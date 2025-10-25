from typing import Dict
import os
import json
import re
import joblib
from azure.storage.blob import BlobServiceClient

def _download_model(model_container: str, model_blob_path: str, local_path: str, conn_str: str):
    bsc = BlobServiceClient.from_connection_string(conn_str)
    container = bsc.get_container_client(model_container)
    blob = container.get_blob_client(model_blob_path)
    with open(local_path, "wb") as f:
        f.write(blob.download_blob().readall())

def _simple_text_features(text: str) -> Dict[str, float]:
    # Very small demo features (for a placeholder model)
    length = len(text)
    exclam = text.count("!")
    positive = len(re.findall(r"\b(great|amazing|good|love|win)\b", text.lower()))
    negative = len(re.findall(r"\b(bad|hate|fail|poor|bug)\b", text.lower()))
    return {"length": float(length), "exclam": float(exclam), "pos": float(positive), "neg": float(negative)}

def run_inference(text: str, model_container: str, model_blob_path: str) -> Dict:
    conn = os.getenv("AZURE_STORAGE_CONNECTION_STRING", "")
    if not conn:
        # fallback to heuristic if local dev without blob
        feats = _simple_text_features(text)
        score = (feats["pos"] + 0.5*feats["exclam"]) - (feats["neg"] + 0.001*feats["length"])
        return {"text": text, "score": score, "features": feats, "model": "heuristic"}

    local_model = "/tmp/model.pkl"
    _download_model(model_container, model_blob_path, local_model, conn)

    model = joblib.load(local_model)
    feats = _simple_text_features(text)
    X = [[feats["length"], feats["exclam"], feats["pos"], feats["neg"]]]
    pred = float(model.predict(X)[0])
    return {"text": text, "score": pred, "features": feats, "model": "sklearn-linear-regression"}
