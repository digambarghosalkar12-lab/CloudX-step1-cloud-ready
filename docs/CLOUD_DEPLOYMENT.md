# CloudX deployment guide

CloudX separates the API container from the model provider. The same API can use
local Ollama, Microsoft Foundry, or Amazon Bedrock without changing its Task
Object contract.

## Before deploying

1. Choose a model that supports structured JSON output.
2. Set a long random `CLOUDX_ADMIN_TOKEN`.
3. Put API credentials in the platform secret manager, never in the maintainer UI.
4. Restrict `/admin` using your gateway, identity provider, VPN, or private network.
5. Review logging because request context can contain source code or terminal data.

## Local host with Docker

```bash
./scripts/setup_local.sh
docker compose ps
curl http://127.0.0.1:8000/ready
```

Stop with `docker compose down`. Model and CloudX configuration data remain in
named Docker volumes. Use `docker compose down -v` only when you intentionally
want to remove those volumes.

## Microsoft Foundry + Azure Container Apps

Microsoft recommends the OpenAI v1-compatible endpoint for new Foundry model
integrations. In Foundry:

1. Create a Foundry resource/project.
2. Deploy a model that supports JSON-schema response formatting.
3. Copy its deployment name, API key, and OpenAI v1 endpoint. The endpoint should
   resemble `https://<resource>.openai.azure.com/openai/v1`.
4. Install Docker and Azure CLI, then run `az login`.
5. Export the deployment values and run the helper:

```bash
export AZURE_RESOURCE_GROUP=cloudx-rg
export AZURE_LOCATION=eastus
export FOUNDRY_ENDPOINT=https://YOUR_RESOURCE.openai.azure.com/openai/v1
export FOUNDRY_MODEL=YOUR_DEPLOYMENT_NAME
export FOUNDRY_API_KEY=YOUR_KEY
export CLOUDX_ADMIN_TOKEN="$(openssl rand -hex 24)"
./scripts/deploy_azure_foundry.sh
```

The script builds CloudX into Azure Container Apps, stores the two secrets as
Container Apps secrets, and prints the public URL. For production, add Azure API
Management or another identity-aware gateway and use managed identity where your
model endpoint supports it.

Official references:

- <https://learn.microsoft.com/azure/foundry/foundry-models/concepts/endpoints>
- <https://learn.microsoft.com/azure/container-apps/overview>

## Amazon Bedrock + AWS App Runner

1. Enable access to a Bedrock model that supports structured output.
2. Install Docker and AWS CLI; configure an AWS identity allowed to manage ECR,
   CloudFormation, IAM, and App Runner.
3. Export settings and run:

```bash
export AWS_REGION=us-east-1
export BEDROCK_MODEL_ID=YOUR_BEDROCK_MODEL_OR_INFERENCE_PROFILE_ID
export CLOUDX_ADMIN_TOKEN="$(openssl rand -hex 24)"
./scripts/deploy_aws.sh
```

The script creates an ECR repository when needed, builds and pushes the image,
and deploys `infra/aws-apprunner.yml`. The App Runner instance role receives only
Bedrock model invocation permission. Restrict that policy to specific model or
inference-profile ARNs for production.

Cloud containers are stateless. The maintainer console's saved file can be lost
during a rollout and is not shared between instances; make durable production
changes in the Azure/AWS environment configuration or a central store.

Official references:

- <https://docs.aws.amazon.com/bedrock/latest/userguide/structured-output.html>
- <https://docs.aws.amazon.com/apprunner/latest/dg/develop.html>

## Generic cloud VM

Install Docker, copy the repository, restrict ports with the host firewall, and:

```bash
./scripts/setup_local.sh
```

Expose only port 8000 through an authenticated TLS reverse proxy. Do not publish
Ollama port 11434 to the internet. For a VM deployment, change the Compose mapping
to `127.0.0.1:11434:11434` or remove it if host access is unnecessary.

## Maintainer workflow

1. Visit `https://YOUR_CLOUDX_HOST/admin`.
2. Enter the `CLOUDX_ADMIN_TOKEN` stored in your secret manager.
3. Select a provider and enter its model/deployment details.
4. Save, then call `/ready` and send a representative `/interpret` request.
5. Record approved production changes in infrastructure configuration so they
   survive replicas and redeployments.

Provider examples:

```text
Ollama:   endpoint=http://ollama:11434, model=cloudx-interpreter
Foundry:  endpoint=https://resource.openai.azure.com/openai/v1, model=deployment-name
Bedrock:  region=us-east-1, model=model-or-inference-profile-id
```

## Production checklist

- Pin container images and approve model versions.
- Put a WAF/API gateway and enterprise authentication before CloudX.
- Keep model endpoints private when possible.
- Use a secret manager and rotate credentials and admin tokens.
- Add request limits, rate limits, timeouts, tracing, metrics, and audit logging.
- Run multiple API replicas and capacity-test the model tier.
- Back up or centrally manage runtime configuration.
- Test a new model against `tests/test_cases.json` before switching traffic.
