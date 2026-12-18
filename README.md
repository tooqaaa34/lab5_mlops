# AI381 – Churn Prediction MLOps Platform

A Machine Learning Operations (MLOps) project that develops, evaluates, packages, and deploys a customer churn prediction API using automated ML pipelines, Docker, Kubernetes, and GitOps.

## 1. Project Overview

This project provides a machine learning service that predicts the probability of customer churn based on customer information.

The platform combines machine learning workflows with deployment automation, monitoring, and infrastructure management.

**Main technologies:**
- Python 3.12
- FastAPI
- Scikit-learn
- MLflow
- Docker
- Kubernetes
- Kustomize
- Argo CD
- Prometheus
- Evidently
- Terraform
- GitHub Actions
- GitHub Container Registry (GHCR)

## 2. System Architecture

The project consists of several connected components:

1. **Machine Learning Pipeline:** Trains and evaluates churn prediction models.
2. **Experiment Tracking:** Uses MLflow to track experiments and candidate models.
3. **Model Promotion:** Selects candidates according to model performance and latency requirements.
4. **API Service:** Exposes prediction, health, and metrics endpoints through FastAPI.
5. **Containerization:** Packages the application and model into a Docker image.
6. **CI/CD:** Automates code validation, testing, image building, security scanning, and publishing.
7. **Kubernetes Deployment:** Manages application replicas, networking, and autoscaling.
8. **GitOps:** Uses Argo CD to synchronize Kubernetes resources with the GitHub repository.
9. **Monitoring:** Exposes Prometheus metrics and provides data drift reporting.

## 3. Repository Structure

```text
.
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── train.yml
├── artifacts/
├── data/
├── deploy/
│   ├── argocd/
│   │   └── application.yaml
│   ├── base/
│   │   ├── deployment.yaml
│   │   ├── service.yaml
│   │   ├── hpa.yaml
│   │   ├── gateway.yaml
│   │   ├── httproute.yaml
│   │   ├── servicemonitor.yaml
│   │   ├── namespace.yaml
│   │   └── kustomization.yaml
│   └── platform/
│       └── gatewayclass.yaml
├── infra/
│   ├── main.tf
│   ├── variables.tf
│   ├── outputs.tf
│   └── versions.tf
├── scripts/
│   ├── drift_report.py
│   ├── local_pipeline.ps1
│   ├── promote.py
│   └── smoke_test.sh
├── src/
│   ├── app/
│   │   └── main.py
│   ├── train/
│   │   ├── train.py
│   │   └── train_mlflow.py
│   └── schema.py
├── tests/
│   ├── conftest.py
│   ├── test_api.py
│   ├── test_data.py
│   └── test_model.py
├── Dockerfile
├── docker-compose.deploy.yml
├── docker-compose.mlflow.yml
├── requirements.txt
├── requirements-dev.txt
├── requirements-mlops.txt
├── MODEL_SELECTION.md
├── COST.md
└── sample_request.json
```

## 4. Machine Learning Pipeline

The project uses a churn prediction dataset and a preprocessing pipeline that handles numerical and categorical features.

### Model Training

The basic training pipeline uses Logistic Regression with:
- StandardScaler for numerical features.
- OneHotEncoder for categorical features.
- An 80/20 train-test split.
- Stratified sampling.
- ROC-AUC and F1 evaluation metrics.

A minimum ROC-AUC threshold of 0.70 is enforced as a model quality gate.

### Experiment Tracking

The MLflow training pipeline evaluates three candidate models:

- Logistic Regression
- Random Forest
- Gradient Boosting

Experiments track:
- Model parameters.
- ROC-AUC and F1 scores.
- Prediction latency.
- Model size.
- Data version and hash.
- Git commit information.
- F1 performance across contract segments.

### Model Promotion

The promotion script selects a candidate based on performance and deployment constraints.

Current promotion settings:

| Rule | Value |
|---|---:|
| Maximum latency | 25 ms |
| Minimum F1 improvement | 0.005 |
| Selection metric | F1 |

The selected model is registered in MLflow under `churn-model` with the `champion` alias.

Promoted artifacts include:

- `artifacts/model.joblib`
- `artifacts/metadata.json`
- `artifacts/champion.json`

## 5. API Endpoints

The FastAPI application provides the following endpoints:

| Endpoint | Method | Description |
|---|---|---|
| `/health` | GET | Health check and model metadata |
| `/predict` | POST | Predicts customer churn probability |
| `/metrics` | GET | Exposes Prometheus metrics |

### Sample Prediction Request

The application expects customer information such as:

- `tenure_months`
- `monthly_charges`
- `contract`
- `internet_service`
- `support_calls`

Example:

```json
{
  "tenure_months": 12,
  "monthly_charges": 75.5,
  "contract": "month-to-month",
  "internet_service": "fiber",
  "support_calls": 3
}
```

The prediction response includes the churn probability and model version.

## 6. Docker

The Dockerfile uses a multi-stage build:

- Builder stage installs dependencies and prepares the model.
- Runtime stage creates a smaller application image.
- The application runs as a non-root user.
- The container exposes port 8000.
- A Docker health check monitors `/health`.

Build the image:

```bash
docker build -t churn-api:local .
```

Run the container:

```bash
docker run -d --name churn-api -p 8000:8000 churn-api:local
```

Test the API:

```bash
curl http://localhost:8000/health
```

## 7. CI/CD with GitHub Actions

The project includes two GitHub Actions workflows.

### CI Workflow

File: `.github/workflows/ci.yml`

The CI workflow:
1. Installs Python dependencies.
2. Runs Ruff linting.
3. Trains the model and checks the quality gate.
4. Runs automated tests.
5. Builds the Docker image after successful tests.
6. Runs API smoke tests.
7. Scans the image using Trivy.
8. Publishes the image to GHCR.

Images are tagged using the Git commit SHA.

### Training and Promotion Workflow

File: `.github/workflows/train.yml`

This workflow:
1. Starts an MLflow tracking server.
2. Retrieves the existing champion when available.
3. Trains candidate models.
4. Executes the model promotion gate.
5. Reports whether the candidate was promoted or blocked.

**Implementation note:** The final image-building and deployment stages after promotion are still marked as TODO in this workflow.

## 8. Kubernetes Deployment

The application is configured to run inside Kubernetes using the following resources:

| Resource | Purpose |
|---|---|
| Deployment | Runs two application replicas |
| Service | Exposes the API internally |
| HorizontalPodAutoscaler | Scales between 2 and 6 replicas |
| Gateway | Provides HTTP entry point |
| HTTPRoute | Routes incoming requests to the API |
| ServiceMonitor | Configures Prometheus metric collection |
| GatewayClass | Connects to Envoy Gateway |

### Autoscaling

The Horizontal Pod Autoscaler uses CPU utilization as its scaling metric.

- Minimum replicas: 2
- Maximum replicas: 6
- Target CPU utilization: 60%

### Container Security

The Kubernetes Deployment includes:
- Non-root execution.
- Read-only root filesystem.
- Dropped Linux capabilities.
- Disabled privilege escalation.
- CPU and memory requests and limits.
- Startup, readiness, and liveness probes.

## 9. GitOps with Argo CD

Argo CD manages the Kubernetes application using the repository as its desired state.

Configuration:
- Repository: `https://github.com/tooqaaa34/lab5_mlops.git`
- Branch: `main`
- Manifest path: `deploy/base`
- Kubernetes namespace: `churn`

Automated synchronization is enabled with:
- Automatic pruning.
- Self-healing.
- Namespace creation.

Changes committed to the Git repository can therefore be synchronized with the Kubernetes cluster by Argo CD.

## 10. Monitoring and Data Drift

### Prometheus Metrics

The API exposes application metrics through `/metrics`, including:

- HTTP request counts.
- HTTP request duration.
- Churn prediction probability distribution.

The ServiceMonitor is configured to scrape metrics every 15 seconds.

### Data Drift Detection

The project uses Evidently to compare:

- Reference dataset: `data/churn_v1.csv`
- Current dataset: `data/churn_v2.csv`

The drift report evaluates selected numerical and categorical features.

Generated reports:

```text
artifacts/drift/drift_report.html
artifacts/drift/drift_report.json
```

Run the drift report:

```bash
python scripts/drift_report.py
```

## 11. Automated Testing

The project includes API, data, and model tests.

| Test File | Coverage |
|---|---|
| `test_api.py` | API responses, validation, prediction behavior, and metrics |
| `test_data.py` | Dataset schema validation |
| `test_model.py` | Model loading, quality gate, and prediction consistency |

Run the tests:

```bash
pytest -q tests
```

Run linting:

```bash
ruff check .
```

## 12. Smoke Testing

The smoke test script checks whether a running service is healthy and capable of making predictions.

Run locally:

```bash
bash scripts/smoke_test.sh http://localhost:8000
```

It checks:
- `/health` availability.
- `/predict` functionality.
- Probability range.
- Model version availability.

## 13. Infrastructure and Cost Considerations

The `infra/` directory contains Terraform configuration for a local Docker deployment.

The optional PowerShell pipeline is:

```powershell
.\scripts\local_pipeline.ps1
```

It performs Terraform formatting, validation, planning, application, and an API health check.

The project also includes `COST.md`, which compares Azure Kubernetes Service (AKS) with Azure Container Apps.

AKS is considered suitable for this project because it demonstrates Kubernetes deployments, autoscaling, Gateway API, monitoring, and GitOps.

Refer to `COST.md` for the full comparison.

## 14. Model Selection Documentation

`MODEL_SELECTION.md` provides a template for documenting:
- Candidate model performance.
- Model latency and size.
- Performance across data segments.
- Selected champion and justification.
- Promotion decisions.

The actual experiment results should be recorded there after running the model selection process.

## 15. Project Status and Implementation Notes

The repository contains implementations for model training, API serving, Docker packaging, CI validation, candidate promotion, Kubernetes manifests, and Argo CD configuration.

Some integration steps remain separate or incomplete:

- The training workflow's final image build and deployment stages are marked TODO.
- The smoke test script exists but is not invoked by the training workflow.
- Kubernetes deployment depends on the required cluster components, including an Envoy Gateway controller and a compatible Prometheus monitoring stack.
- Terraform provides a separate local Docker deployment path rather than provisioning the Kubernetes cluster.

These distinctions are documented to reflect the current repository implementation accurately.

---

**Course:** AI381 – Machine Learning Operations  
**Institution:** Jordan University of Science and Technology (JUST)
