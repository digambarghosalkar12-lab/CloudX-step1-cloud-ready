# CloudX — Request Understanding Engine

## Frozen responsibility

Step 1 understands a request and emits a validated Task Object.

It must not:

- plan
- solve
- diagnose
- execute
- select tools
- select models
- authorize actions

## Runtime

```text
Client
  |
  v
FastAPI /interpret
  |
  v
Input Envelope
(context + user_request)
  |
  v
Configured provider: Ollama, Microsoft Foundry, or Amazon Bedrock
  |
  v
Ollama structured output JSON Schema
  |
  v
Pydantic TaskObject validation
  |
  v
Deterministic reference validation
  |
  v
Final Task Object
```

## Scale-out principle

The API is intentionally stateless. At organizational scale, run multiple API
replicas behind a gateway/load balancer and use a separate model-serving tier.

The local Docker Compose stack is a learning/reference deployment. CloudX keeps
the Task Object contract stable while its model provider is changed through
environment configuration or the authenticated maintainer console.
