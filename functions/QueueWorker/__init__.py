import json
import logging
import os
from typing import Dict, Any

import azure.functions as func

from .shared.ml_inference import run_inference

MODEL_CONTAINER = os.getenv("MODEL_BLOB_CONTAINER", "models")
MODEL_PATH = os.getenv("MODEL_BLOB_PATH", "models/model.pkl")
RESULTS_CONTAINER = os.getenv("RESULTS_CONTAINER", "results")

app = func.FunctionApp()

@app.function_name(name="QueueWorker")
@app.service_bus_queue_trigger(
    arg_name="msg",
    queue_name="%SERVICE_BUS_QUEUE_NAME%",
    connection="SERVICE_BUS_CONNECTION_STRING"
)
def queue_worker(msg: func.ServiceBusMessage):
    body = msg.get_body().decode("utf-8")
    logging.info("Queue message received: %s", body)

    try:
        payload: Dict[str, Any] = json.loads(body)
        job_id = payload["job_id"]
        text = payload["text"]
    except Exception as e:
        logging.exception("Invalid message format: %s", e)
        return

    result = run_inference(text, model_container=MODEL_CONTAINER, model_blob_path=MODEL_PATH)

    # Persist result JSON to Blob Storage
    from azure.storage.blob import BlobServiceClient
    conn = os.getenv("AZURE_STORAGE_CONNECTION_STRING", "")
    if not conn:
        logging.error("Missing AZURE_STORAGE_CONNECTION_STRING")
        return
    bsc = BlobServiceClient.from_connection_string(conn)
    container = bsc.get_container_client(RESULTS_CONTAINER)
    try:
        container.create_container()
    except Exception:
        pass  # already exists

    blob = container.get_blob_client(f"{job_id}.json")
    blob.upload_blob(json.dumps(result), overwrite=True)
    logging.info("Wrote results for job_id=%s", job_id)
