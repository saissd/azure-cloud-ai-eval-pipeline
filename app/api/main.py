from fastapi import FastAPI, HTTPException
from azure.storage.blob import BlobServiceClient
import os
import json

app = FastAPI(title="Cloud AI Status API")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    conn = os.getenv("AZURE_STORAGE_CONNECTION_STRING", "")
    if not conn:
        raise HTTPException(500, "Storage connection not configured")
    container = os.getenv("RESULTS_CONTAINER", "results")

    bsc = BlobServiceClient.from_connection_string(conn)
    cc = bsc.get_container_client(container)

    blob = cc.get_blob_client(f"{job_id}.json")
    if not blob.exists():
        raise HTTPException(404, f"job_id={job_id} not found")
    data = blob.download_blob().readall().decode("utf-8")
    return json.loads(data)
