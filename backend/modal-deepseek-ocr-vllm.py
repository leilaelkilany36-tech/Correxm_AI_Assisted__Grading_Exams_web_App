from __future__ import annotations

import os
from typing import Any

# hada example dyal deployment on modal.com an inference platform
import modal

APP_NAME = os.environ.get("MODAL_APP_NAME", "deepseek-ocr-vllm")
VLLM_PORT = int(os.environ.get("VLLM_PORT", "8000"))

MODEL_NAME = os.environ.get("MODEL_NAME", "deepseek-ai/DeepSeek-OCR")
MODEL_REVISION = os.environ.get("MODEL_REVISION", "")
SERVED_MODEL_NAME = os.environ.get("SERVED_MODEL_NAME", MODEL_NAME)

GPU = os.environ.get("MODAL_GPU", "A10G")
SCALEDOWN_WINDOW_S = int(os.environ.get("SCALEDOWN_WINDOW_S", str(15 * 60)))
STARTUP_TIMEOUT_S = int(os.environ.get("STARTUP_TIMEOUT_S", str(20 * 60)))
MAX_INPUTS = int(os.environ.get("MAX_INPUTS", "32"))

FAST_BOOT = os.environ.get("FAST_BOOT", "1") == "1"

VLLM_VERSION = os.environ.get("VLLM_VERSION", "0.11.2")
HUGGINGFACE_HUB_VERSION = os.environ.get("HUGGINGFACE_HUB_VERSION", "0.36.0")
FLASHINFER_VERSION = os.environ.get("FLASHINFER_VERSION", "0.5.2")

HF_CACHE_VOL = modal.Volume.from_name("huggingface-cache", create_if_missing=True)
VLLM_CACHE_VOL = modal.Volume.from_name("vllm-cache", create_if_missing=True)


vllm_image = (
    modal.Image.from_registry("nvidia/cuda:12.8.0-devel-ubuntu22.04", add_python="3.12")
    .entrypoint([])
    .uv_pip_install(
        f"vllm=={VLLM_VERSION}",
        f"huggingface-hub=={HUGGINGFACE_HUB_VERSION}",
        f"flashinfer-python=={FLASHINFER_VERSION}",
        "addict",
        "matplotlib",
        "pillow",
        "openai",
    )
    .env({"HF_XET_HIGH_PERFORMANCE": "1", "HF_HOME": "/root/.cache/huggingface"})
)


app = modal.App(APP_NAME)


@app.function(
    image=vllm_image,
    gpu=GPU,
    scaledown_window=SCALEDOWN_WINDOW_S,
    timeout=STARTUP_TIMEOUT_S,
    volumes={
        "/root/.cache/huggingface": HF_CACHE_VOL,
        "/root/.cache/vllm": VLLM_CACHE_VOL,
    },
)
@modal.concurrent(max_inputs=MAX_INPUTS)
@modal.web_server(port=VLLM_PORT, startup_timeout=STARTUP_TIMEOUT_S)
def serve() -> None:
    import subprocess

    cmd: list[str] = [
        "vllm",
        "serve",
        "--uvicorn-log-level=info",
        MODEL_NAME,
        "--served-model-name",
        SERVED_MODEL_NAME,
        "--host",
        "0.0.0.0",
        "--port",
        str(VLLM_PORT),
        "--logits-processors",
        "vllm.model_executor.models.deepseek_ocr:NGramPerReqLogitsProcessor",
        "--no-enable-prefix-caching",
        "--mm-processor-cache-gb",
        "0",
        "--trust-remote-code",
    ]

    if MODEL_REVISION:
        cmd += ["--revision", MODEL_REVISION]

    cmd += ["--enforce-eager" if FAST_BOOT else "--no-enforce-eager"]

    print("Launching vLLM:", " ".join(cmd), flush=True)

    subprocess.Popen(" ".join(cmd), shell=True)