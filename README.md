# Azure Cloud AI Evaluation Pipeline

Production-ready, human-readable reference project for a **Cloud AI Engineer** role focused on **Azure PaaS**:
- **Azure Functions** (HTTP trigger + Service Bus queue trigger)
- **Azure Service Bus** (decoupled ingestion → processing)
- **Azure Blob Storage** (models + results)
- **Azure App Service** hosting a small **FastAPI** status API
- **API Management** (optional) to front the HTTP ingress
- **NSGs / networking-ready** (documented)
- **Terraform IaC**, **GitHub Actions CI/CD**, **Docker**

> End-to-end flow: `Client → (HTTP) Azure Function Ingest → Service Bus Queue → Queue Worker Function → Model Inference → Blob Output → Status API`

---

## Architecture

```
           +-------------------+            +------------------+
Client --> | HTTP Function     | --enqueue->| Service Bus Queue|
           +-------------------+            +------------------+
                                                        |
                                                        v
                                              +-------------------+
                                              | Queue Worker Fn   |
                                              |  - pulls model    |
                                              |    from Blob      |
                                              |  - runs inference |
                                              |  - writes results |
                                              +-------------------+
                                                        |
                                                        v
                                               +------------------+
                                               | Blob Storage     |
                                               |  (results)       |
                                               +------------------+

                  +-------------------+
                  | FastAPI (AppSvc)  | --> /health, /jobs/{id}
                  +-------------------+
```

- **functions/HttpIngest**: receives a JSON payload (`text`, optional `job_id`), validates, enqueues to **Service Bus**.
- **functions/QueueWorker**: queue-triggered function. Downloads `model.pkl` from **Blob**, runs a lightweight inference (sentiment & keyword-score demo), writes result JSON to Blob as `results/{job_id}.json`.
- **app/api**: small **FastAPI** app to check health and fetch job results by ID.
- **infra/terraform**: creates Resource Group, Storage Account, Service Bus, Function App, App Service plan/site, and (optional) API Management instance.
- **model**: local script to train a tiny model and upload it to Blob.

> Secrets are provided via **App Settings**/**Function App settings**; `local.settings.json` is templated and **ignored** from source control.

---

## Quick Start (Dev)

```bash
# 1) Create virtual env
python -m venv .venv && source .venv/bin/activate

# 2) Install deps (Functions, Azure SDKs, FastAPI, ML)
pip install -r requirements.txt

# 3) (Optional) Train dummy model locally
python model/train.py

# 4) Start Functions locally (requires Azure Functions Core Tools installed)
# func start  # documented in README; do locally if desired

# 5) Run FastAPI app
uvicorn app.api.main:app --reload
```

---

## Deploy (Terraform)

1. Log in and select subscription:
```bash
az login
az account set --subscription "<YOUR_SUBSCRIPTION_ID>"
```

2. Initialize & apply Terraform:
```bash
cd infra/terraform
terraform init
terraform apply -var 'prefix=cloudai' -var 'location=eastus'
```

3. Set **App Settings** (Function & App Service) in Azure Portal or via CLI:
- `AZURE_STORAGE_CONNECTION_STRING`
- `SERVICE_BUS_CONNECTION_STRING`
- `SERVICE_BUS_QUEUE_NAME`
- `MODEL_BLOB_CONTAINER`
- `MODEL_BLOB_PATH` (e.g., `models/model.pkl`)

> GitHub Actions workflow is provided (`.github/workflows/deploy.yml`) with placeholders for secrets.

---

## API Examples

### Ingest (HTTP Function)
```bash
curl -X POST "https://<function-hostname>/api/ingest"   -H "Content-Type: application/json"   -d '{"text":"This is amazing! Azure Functions are great.","job_id":"abc123"}'
```

### Check status (FastAPI)
```bash
curl "https://<appservice-hostname>/jobs/abc123"
```

---

## Notes
- This project is **runnable-ready** but safe to commit. No secrets included.
- Swappable to AWS/GCP with minimal changes, but written for **Azure-first**.

MIT License.
