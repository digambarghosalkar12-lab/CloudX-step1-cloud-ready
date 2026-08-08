import hmac

import requests
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse

from .config import (
    ADMIN_TOKEN,
    APP_NAME,
    APP_VERSION,
    RuntimeConfig,
    get_runtime_config,
    provider_secret_is_configured,
    save_runtime_config,
)
from .interpreter import InterpreterError, interpret_request
from .models import InterpreterInput, TaskObject

app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description="CloudX turns a request and immediate context into a validated Task Object.",
)


def _require_admin(authorization: str | None) -> None:
    if not ADMIN_TOKEN:
        raise HTTPException(503, "Set CLOUDX_ADMIN_TOKEN to enable configuration changes.")
    supplied = (authorization or "").removeprefix("Bearer ")
    if not hmac.compare_digest(supplied, ADMIN_TOKEN):
        raise HTTPException(401, "Invalid admin token.")


@app.get("/")
def root():
    return {
        "name": "CloudX",
        "component": "request-understanding-engine",
        "version": APP_VERSION,
        "status": "ready",
        "maintainer_console": "/admin",
        "documentation": "/docs",
    }


@app.get("/health")
def health():
    config = get_runtime_config()
    return {
        "status": "ok",
        "component": "request-understanding-engine",
        "version": APP_VERSION,
        "provider": config.provider,
        "model": config.model,
    }


@app.get("/ready")
def ready():
    config = get_runtime_config()
    if not provider_secret_is_configured(config.provider):
        raise HTTPException(503, f"{config.provider} credentials are not configured.")
    if config.provider == "ollama":
        try:
            response = requests.get(f"{config.endpoint.rstrip('/')}/api/tags", timeout=3)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise HTTPException(503, "Ollama is unavailable.") from exc
    return {"status": "ready", "provider": config.provider, "model": config.model}


@app.post("/interpret", response_model=TaskObject)
def interpret(payload: InterpreterInput):
    try:
        return interpret_request(payload)
    except InterpreterError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/admin", response_class=HTMLResponse, include_in_schema=False)
def admin_console():
    return HTMLResponse(ADMIN_PAGE)


@app.get("/admin/config", response_model=RuntimeConfig)
def read_config(authorization: str | None = Header(default=None)):
    _require_admin(authorization)
    return get_runtime_config()


@app.put("/admin/config", response_model=RuntimeConfig)
def update_config(
    config: RuntimeConfig, authorization: str | None = Header(default=None)
):
    _require_admin(authorization)
    return save_runtime_config(config)


ADMIN_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CloudX Maintainer Console</title><style>
:root{font-family:Inter,system-ui,sans-serif;color:#e8eef9;background:#07111f;color-scheme:dark}
body{margin:0;background:radial-gradient(circle at top right,#15335c 0,#07111f 42%);min-height:100vh}
main{max-width:820px;margin:auto;padding:56px 24px}.brand{color:#67e8f9;letter-spacing:.14em;text-transform:uppercase;font-weight:800}
h1{font-size:clamp(2rem,6vw,4rem);margin:.2em 0}.lead{color:#9fb0c8;max-width:650px;line-height:1.6}
.card{margin-top:30px;padding:28px;border:1px solid #284365;border-radius:18px;background:#0c1a2bd9;box-shadow:0 24px 80px #0007}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}label{display:grid;gap:8px;color:#b8c7dc;font-size:.9rem}
input,select{box-sizing:border-box;width:100%;padding:12px;border:1px solid #36516f;border-radius:9px;background:#07111f;color:#fff}
.wide{grid-column:1/-1}.actions{display:flex;gap:12px;margin-top:22px;align-items:center}button{padding:12px 20px;border:0;border-radius:9px;background:#22d3ee;color:#06202a;font-weight:800;cursor:pointer}
#status{color:#9fb0c8}.note{font-size:.85rem;color:#8295af;margin-top:18px}@media(max-width:620px){.grid{grid-template-columns:1fr}.wide{grid-column:auto}}
</style></head><body><main><div class="brand">CloudX</div><h1>Maintainer console</h1>
<p class="lead">Change the active model provider without rebuilding the service. Secrets are never displayed or stored here; supply them through your cloud secret manager or environment.</p>
<section class="card"><div class="grid">
<label class="wide">Admin token<input id="token" type="password" autocomplete="current-password" placeholder="CLOUDX_ADMIN_TOKEN"></label>
<label>Provider<select id="provider"><option>ollama</option><option>foundry</option><option>bedrock</option></select></label>
<label>Model / deployment name<input id="model"></label>
<label class="wide">Endpoint<input id="endpoint" placeholder="https://resource.openai.azure.com/openai/v1"></label>
<label>AWS region<input id="aws_region"></label><label>Temperature<input id="temperature" type="number" min="0" max="2" step="0.1"></label>
<label>Timeout in seconds<input id="timeout_seconds" type="number" min="5" max="600"></label></div>
<div class="actions"><button onclick="loadConfig()">Load</button><button onclick="saveConfig()">Save changes</button><span id="status"></span></div>
<p class="note">Foundry uses FOUNDRY_API_KEY. Bedrock uses the workload's AWS IAM role. Restarting is not required; each new request reads the saved configuration.</p></section></main>
<script>
const fields=['provider','model','endpoint','aws_region','temperature','timeout_seconds'];
const auth=()=>({'Authorization':'Bearer '+document.getElementById('token').value,'Content-Type':'application/json'});
const status=t=>document.getElementById('status').textContent=t;
async function loadConfig(){status('Loading…');const r=await fetch('/admin/config',{headers:auth()});if(!r.ok){status((await r.json()).detail);return}const c=await r.json();fields.forEach(k=>document.getElementById(k).value=c[k]);status('Configuration loaded.');}
async function saveConfig(){const c={};fields.forEach(k=>c[k]=document.getElementById(k).value);c.temperature=Number(c.temperature);c.timeout_seconds=Number(c.timeout_seconds);status('Saving…');const r=await fetch('/admin/config',{method:'PUT',headers:auth(),body:JSON.stringify(c)});status(r.ok?'Saved. New requests use this configuration.':(await r.json()).detail);}
</script></body></html>"""
