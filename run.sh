#!/bin/sh
set -eu

script=$(realpath "$0")
cd "$(dirname "$script")/../ComfyUI"
. venv/bin/activate

export PYTORCH_ENABLE_MPS_FALLBACK="${PYTORCH_ENABLE_MPS_FALLBACK:-1}"
exec venv/bin/python main.py --listen --preview-method auto --use-pytorch-cross-attention "$@"
