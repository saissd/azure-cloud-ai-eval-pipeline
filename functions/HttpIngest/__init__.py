import json
import logging
import os
import uuid
from typing import Any, Dict

import azure.functions as func
from azure.servicebus import ServiceBusClient, ServiceBusMessage

SERVICE_BUS_CONNECTION = os.getenv("SERVICE_BUS_CONNECTION_STRING", "")
SERVICE_BUS_QUEUE = os.getenv("SERVICE_BUS_QUEUE_NAME", "jobs")

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)

def _enqueue(payload: Dict[str, Any]):
    if not SERVICE_BUS_CONNECTION:
        logging.error("Missing SERVICE_BUS_CONNECTION_STRING")
        raise RuntimeError("Service Bus connection string not set")
    with ServiceBusClient.from_connection_string(SERVICE_BUS_CONNECTION) as client:
        sender = client.get_queue_sender(queue_name=SERVICE_BUS_QUEUE)
        with sender:
            sender.send_messages(ServiceBusMessage(json.dumps(payload)))

@app.function_name(name="HttpIngest")
@app.route(route="ingest", methods=["POST"])
def http_ingest(req: func.HttpRequest) -> func.HttpResponse:
    try:
        body = req.get_json()
    except ValueError:
        return func.HttpResponse("Invalid JSON", status_code=400)

    text = body.get("text")
    job_id = body.get("job_id") or str(uuid.uuid4())

    if not text or not isinstance(text, str):
        return func.HttpResponse("Field 'text' (string) is required", status_code=400)

    payload = {"job_id": job_id, "text": text}
    logging.info("Enqueuing payload: %s", payload)
    _enqueue(payload)

    return func.HttpResponse(
        json.dumps({"status": "queued", "job_id": job_id}),
        status_code=202,
        mimetype="application/json"
    )
