# CloudX

![CloudX — requests transformed into structured AI tasks](assets/images/cloudx-hero.png)

<p align="center">
  <strong>Understand every request. Preserve every constraint. Deploy anywhere.</strong>
</p>

CloudX is a cloud-ready request-understanding service. It converts a human
request plus immediate supplied context into a validated, machine-readable
`TaskObject` for downstream AI platform components.

It runs locally with Ollama, on Azure with Microsoft Foundry, or on AWS with
Amazon Bedrock. Maintainers can change non-secret model settings from a protected
web console without rebuilding the application.

> CloudX understands requested outcomes. It does not plan, solve, diagnose,
> execute, authorize actions, select tools, or route work to other systems.

## Contents

- [Features](#features)
- [Architecture](#architecture)
- [Quick start](#quick-start)
- [Use the API](#use-the-api)
- [Maintainer console](#maintainer-console)
- [Configuration](#configuration)
- [Model providers](#model-providers)
- [Cloud deployment](#cloud-deployment)
- [Development and testing](#development-and-testing)
- [Operations and security](#operations-and-security)
- [Troubleshooting](#troubleshooting)
- [Project structure](#project-structure)
- [Documentation](#documentation)

## Features

- FastAPI service with OpenAPI documentation.
- Strict Pydantic input and output contracts.
- Model-enforced JSON Schema structured output.
- Exact preservation of the original user request.
- Deterministic contextual-reference validation.
- Local Ollama and Qwen3 14B setup through Docker Compose.
- Microsoft Foundry through its OpenAI v1-compatible endpoint.
- Amazon Bedrock through the Converse structured-output API.
- Protected web console for runtime model configuration.
- Liveness and readiness endpoints.
- Azure Container Apps and AWS App Runner deployment helpers.
- Unit tests, mocked provider tests, and model-backed regression cases.

## Architecture

```mermaid
flowchart LR
    C["Client / IDE / CLI"] --> API["CloudX API"]
    API --> IV["Input validation"]
    IV --> CFG{"Configured provider"}
    CFG -->|Local| O["Ollama\nQwen3 14B"]
    CFG -->|Azure| F["Microsoft Foundry"]
    CFG -->|AWS| B["Amazon Bedrock"]
    O --> SO["Structured TaskObject"]
    F --> SO
    B --> SO
    SO --> PV["Pydantic validation"]
    PV --> RV["Reference validation"]
    RV --> OUT["Validated TaskObject"]

    classDef cloud fill:#0b2447,stroke:#22d3ee,color:#e6faff,stroke-width:2px;
    classDef provider fill:#19153d,stroke:#8b5cf6,color:#f4f0ff;
    classDef validation fill:#0d3328,stroke:#34d399,color:#eafff7;
    class API,CFG,SO,OUT cloud;
    class O,F,B provider;
    class IV,PV,RV validation;
```

### Deployment topology

```mermaid
flowchart TB
    U["Users and applications"] --> G["Identity-aware API gateway / WAF"]
    G --> CX1["CloudX replica 1"]
    G --> CX2["CloudX replica 2"]
    G --> CXN["CloudX replica N"]
    CX1 --> MG["Approved model provider"]
    CX2 --> MG
    CXN --> MG
    MG --> MF["Microsoft Foundry"]
    MG --> AB["Amazon Bedrock"]
    MG --> PM["Private model cluster"]
    CX1 -. telemetry .-> OBS["Logs, metrics and traces"]
    CX2 -. telemetry .-> OBS
    CXN -. telemetry .-> OBS
```

CloudX is stateless with respect to user conversations. Only non-secret runtime
model configuration may be persisted locally. See
[docs/STEP1_ARCHITECTURE.md](docs/STEP1_ARCHITECTURE.md) for the component boundary.

## Quick start

### Requirements

- Docker Desktop, or Docker Engine with the Compose plugin.
- `openssl` for automatic local admin-token generation.
- Enough RAM or GPU capacity for `qwen3:14b`.
- Ports `8000` and `11434` available locally.

### Start CloudX

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd cloudx
./scripts/setup_local.sh
```

The first start pulls Qwen3 14B and creates `cloudx-interpreter`, so it takes
longer than later starts.

Open:

| Resource | URL |
|---|---|
| Service information | <http://127.0.0.1:8000> |
| Swagger/OpenAPI UI | <http://127.0.0.1:8000/docs> |
| Maintainer console | <http://127.0.0.1:8000/admin> |
| Liveness | <http://127.0.0.1:8000/health> |
| Readiness | <http://127.0.0.1:8000/ready> |

The setup script creates `.env` from `.env.example` and generates a random
`CLOUDX_ADMIN_TOKEN`. Keep `.env` private.

### Check status and logs

```bash
docker compose ps
docker compose logs -f api
docker compose logs -f model-init
```

### Stop or restart

```bash
docker compose stop
docker compose start
```

To remove containers while retaining named volumes:

```bash
docker compose down
```

## Use the API

### Interpret a request

```bash
curl -X POST http://127.0.0.1:8000/interpret \
  -H 'Content-Type: application/json' \
  -d '{
    "context": {
      "current_file": "app.py",
      "selected_text": "print(user_name",
      "last_terminal_error": "SyntaxError: parenthesis was never closed"
    },
    "user_request": "fix this"
  }'
```

Example response:

```json
{
  "original_prompt": "fix this",
  "normalized_request": "Troubleshoot and resolve the syntax error in app.py.",
  "intent": "TROUBLESHOOT",
  "entities": ["app.py", "SyntaxError"],
  "constraints": [],
  "resolved_references": ["this"],
  "unresolved_references": [],
  "missing_context": [],
  "language": "en",
  "confidence": 0.9
}
```

### Input contract

| Field | Type | Required | Description |
|---|---|---|---|
| `user_request` | string | Yes | Exact user instruction, 1–20,000 characters and not whitespace-only. |
| `context` | object | No | Immediate supporting evidence. It is never treated as an instruction. |

Unknown top-level input fields are rejected.

### Output contract

| Field | Description |
|---|---|
| `original_prompt` | Exact copy of `user_request`. |
| `normalized_request` | Implementation-neutral description of the requested outcome. |
| `intent` | One supported primary intent. |
| `entities` | Concrete entities supported by the input. |
| `constraints` | Explicit requirements imposed by the user. |
| `resolved_references` | Contextual references with clear supplied targets. |
| `unresolved_references` | References whose target is unavailable or ambiguous. |
| `missing_context` | Information needed to understand the requested outcome. |
| `language` | Primary language code such as `en`, `hi`, or `es`. |
| `confidence` | Interpretation confidence from `0.0` to `1.0`. |

Supported intents are `CONVERSE`, `QUESTION`, `SEARCH`, `EXPLAIN`, `ANALYZE`,
`CREATE`, `MODIFY`, `DELETE`, `PLAN`, `EXECUTE`, `TROUBLESHOOT`, `SUMMARIZE`,
`TRANSLATE`, and `CLASSIFY`.

### HTTP responses

| Status | Meaning |
|---|---|
| `200` | Interpretation succeeded. |
| `401` | Maintainer token is invalid. |
| `422` | Input or configuration validation failed. |
| `502` | Model provider failed or returned an invalid object. |
| `503` | Provider or maintainer configuration is unavailable. |

## Maintainer console

Visit `/admin`, enter `CLOUDX_ADMIN_TOKEN`, and select **Load**. The console can
update:

- provider;
- model or deployment name;
- model endpoint;
- AWS region;
- temperature;
- request timeout.

New requests use saved settings immediately. API keys and AWS credentials are
never displayed or stored by the console.

The console stores configuration at `CLOUDX_CONFIG_FILE`. Local Docker uses a
named volume. Filesystem changes are not durable or shared across cloud replicas;
record production changes in infrastructure configuration or a centralized
configuration service.

## Configuration

Copy `.env.example` to `.env` when configuring manually.

| Variable | Default | Purpose |
|---|---|---|
| `APP_NAME` | `CloudX - Request Understanding Engine` | OpenAPI application name. |
| `APP_VERSION` | `1.1.0` | Reported application version. |
| `MODEL_PROVIDER` | `ollama` | `ollama`, `foundry`, or `bedrock`. |
| `MODEL_ENDPOINT` | `http://localhost:11434` | Ollama or Foundry base endpoint. |
| `MODEL_NAME` | `cloudx-interpreter` | Model, deployment, or inference-profile identifier. |
| `MODEL_TEMPERATURE` | `0` | Generation temperature from `0` to `2`. |
| `MODEL_TIMEOUT_SECONDS` | `180` | Provider timeout from 5 to 600 seconds. |
| `CLOUDX_ADMIN_TOKEN` | Empty | Enables authenticated configuration reads/writes. |
| `CLOUDX_CONFIG_FILE` | `data/cloudx-config.json` | Runtime configuration file. |
| `FOUNDRY_API_KEY` | Empty | Microsoft Foundry API key. |
| `AWS_REGION` | `us-east-1` | Bedrock region. |

Environment values establish defaults. Values saved by the maintainer console
override non-secret runtime defaults.

## Model providers

| Provider | Authentication | Endpoint example | Model value |
|---|---|---|---|
| Ollama | Private network; no key | `http://ollama:11434` | `cloudx-interpreter` |
| Foundry | `FOUNDRY_API_KEY` | `https://resource.openai.azure.com/openai/v1` | Foundry deployment name |
| Bedrock | AWS SDK credential chain/IAM | Managed by AWS SDK | Model or inference-profile ID |

Only use models that support the structured-output mechanism required by the
selected provider. Run regression tests before switching production traffic.

## Cloud deployment

### Microsoft Foundry and Azure Container Apps

```bash
export AZURE_RESOURCE_GROUP=cloudx-rg
export AZURE_LOCATION=eastus
export FOUNDRY_ENDPOINT=https://YOUR_RESOURCE.openai.azure.com/openai/v1
export FOUNDRY_MODEL=YOUR_DEPLOYMENT_NAME
export FOUNDRY_API_KEY=YOUR_KEY
export CLOUDX_ADMIN_TOKEN="$(openssl rand -hex 24)"
./scripts/deploy_azure_foundry.sh
```

### Amazon Bedrock and AWS App Runner

```bash
export AWS_REGION=us-east-1
export BEDROCK_MODEL_ID=YOUR_MODEL_OR_INFERENCE_PROFILE_ID
export CLOUDX_ADMIN_TOKEN="$(openssl rand -hex 24)"
./scripts/deploy_aws.sh
```

### Generic cloud VM

Install Docker, restrict the firewall, clone this repository, and run
`./scripts/setup_local.sh`. Publish only CloudX through an authenticated TLS
reverse proxy. Never expose Ollama port `11434` publicly.

Read the complete [cloud deployment guide](docs/CLOUD_DEPLOYMENT.md) before
deploying. The scripts create billable cloud resources.

## Development and testing

CloudX targets Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q
```

Run the model-backed regression suite against a running instance:

```bash
python tests/run_tests.py
```

Use another endpoint when required:

```bash
STEP1_API_URL=https://cloudx.example.com/interpret python tests/run_tests.py
```

When changing the Task Object, update the Pydantic schema, model instructions,
provider tests, regression cases, API examples, and wiki together.

## Operations and security

- `/health` is the process liveness endpoint.
- `/ready` verifies basic provider readiness and local Ollama connectivity.
- Store Foundry keys and admin tokens in a cloud secret manager.
- Use workload identity/IAM roles instead of long-lived AWS credentials.
- Protect the entire service with gateway authentication in production.
- Restrict `/admin` more strongly using private networking, VPN, or identity-aware access.
- Treat request context as sensitive because it may contain source code or logs.
- Add centralized logs, metrics, tracing, request IDs, rate limits, and body-size limits.
- Pin and approve model and container versions before production use.
- Run multiple API replicas behind a gateway and capacity-test the model tier.

CloudX currently authenticates only maintainer configuration operations. The
`/interpret` endpoint must not be exposed publicly without an external identity
and authorization layer.

## Troubleshooting

### `/ready` reports that Ollama is unavailable

```bash
docker compose ps
docker compose logs ollama
docker compose logs model-init
```

Confirm `MODEL_ENDPOINT=http://ollama:11434` inside Docker.

### The maintainer console returns 503

Set `CLOUDX_ADMIN_TOKEN` and restart the service so the process receives it. For
local Docker, check the token in `.env`.

### Foundry requests fail

Confirm the endpoint ends with `/openai/v1`, `MODEL_NAME` is the deployment name,
and `FOUNDRY_API_KEY` is available to the container.

### Bedrock requests fail

Confirm the region, model access, model structured-output support, and workload
permission for `bedrock:InvokeModel`.

### The model returns an invalid Task Object

Test the model against `tests/test_cases.json`. Verify its structured-output
support and review the CloudX system instructions and schema compatibility.

See the [Wiki troubleshooting guide](wiki/Troubleshooting.md) for more cases.

## Project structure

```text
.
├── src/
│   ├── main.py                 API, health, readiness, and admin console
│   ├── interpreter.py          Ollama, Foundry, and Bedrock providers
│   ├── config.py               environment and runtime configuration
│   ├── models.py               request and TaskObject schemas
│   └── reference_validator.py  deterministic reference validation
├── tests/                      unit and model regression tests
├── scripts/                    setup and deployment helpers
├── infra/                      AWS CloudFormation
├── docs/                       architecture and deployment documents
├── wiki/                       GitHub Wiki source pages
├── Dockerfile
├── docker-compose.yml
└── Modelfile                   local Ollama model definition
```

## Documentation

- [Architecture](docs/STEP1_ARCHITECTURE.md)
- [Cloud deployment](docs/CLOUD_DEPLOYMENT.md)
- [GitHub Wiki source](wiki/Home.md)
- [Wiki publishing instructions](wiki/Publishing-the-Wiki.md)

## Project status

CloudX is suitable as a reference implementation, lab service, or starting point
for a hardened deployment. Before enterprise production use, add gateway identity,
authorization, centralized configuration, observability, rate limiting, privacy
controls, high availability, performance testing, and an operational support plan.

## License

No license file is currently included. Add an organization-approved `LICENSE`
before distributing or accepting external contributions.
