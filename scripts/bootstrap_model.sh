#!/usr/bin/env bash
set -euo pipefail

ollama pull qwen3:14b
ollama create cloudx-interpreter -f Modelfile

echo "Model ready: cloudx-interpreter"
