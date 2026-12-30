
"""Chat model client supporting local Hugging Face and OpenAI-compatible APIs."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

_local_tokenizer = None
_local_model = None


def _load_local_model():
    """Load the local Qwen model once and reuse it."""
    global _local_tokenizer, _local_model

    if _local_model is None:
        import torch
        from transformers import AutoTokenizer, AutoModelForCausalLM

        model_name = os.environ.get(
            "LLM_MODEL",
            "Qwen/Qwen2.5-1.5B-Instruct"
        )

        _local_tokenizer = AutoTokenizer.from_pretrained(model_name)
        _local_model = AutoModelForCausalLM.from_pretrained(
            model_name,
            torch_dtype="auto",
            device_map="cpu",
            local_files_only=True,
        )

    return _local_tokenizer, _local_model


def _local_chat(
    messages: list[dict],
    temperature: float,
    max_tokens: int,
) -> str:
    """Generate a response using the local Hugging Face model."""
    import torch

    tokenizer, model = _load_local_model()

    prompt = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
    )

    inputs = tokenizer(prompt, return_tensors="pt")

    generation_options = {
        "max_new_tokens": max_tokens,
        "pad_token_id": tokenizer.eos_token_id,
    }

    if temperature > 0:
        generation_options["do_sample"] = True
        generation_options["temperature"] = temperature
    else:
        generation_options["do_sample"] = False

    with torch.inference_mode():
        outputs = model.generate(**inputs, **generation_options)

    new_tokens = outputs[0][inputs["input_ids"].shape[-1]:]

    return tokenizer.decode(
        new_tokens,
        skip_special_tokens=True,
    ).strip()


def _post(url: str, body: dict, headers: dict, timeout: float) -> dict:
    """Send a request to an OpenAI-compatible endpoint."""
    for attempt in range(2):
        req = urllib.request.Request(
            url,
            json.dumps(body).encode(),
            headers,
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return json.load(response)

        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", "replace") if error.code == 400 else ""

            if attempt or not any(
                key in detail for key in ("temperature", "max_tokens")
            ):
                raise

            body = {
                key: value
                for key, value in body.items()
                if key not in ("temperature", "max_tokens")
            }

    raise AssertionError("unreachable")


def chat(
    messages: list[dict],
    temperature: float = 0.0,
    max_tokens: int = 400,
    timeout: float = 120,
) -> str:
    """Return a model response using the selected provider."""

    provider = os.environ.get("LLM_PROVIDER", "openai").lower()

    if provider == "local":
        try:
            return _local_chat(messages, temperature, max_tokens)
        except Exception as error:
            raise RuntimeError(
                f"Local Hugging Face model call failed: {error}"
            ) from error

    base = os.environ.get(
        "LLM_BASE_URL",
        "http://localhost:11434/v1"
    ).rstrip("/")

    key = os.environ.get("LLM_API_KEY", "")

    body = {
        "model": os.environ.get("LLM_MODEL", "llama3.2"),
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    headers = {"Content-Type": "application/json"}

    if key:
        headers["Authorization"] = f"Bearer {key}"
        headers["api-key"] = key

    try:
        result = _post(
            f"{base}/chat/completions",
            body,
            headers,
            timeout,
        )
        return result["choices"][0]["message"]["content"] or ""

    except (
        urllib.error.URLError,
        TimeoutError,
        KeyError,
        IndexError,
        json.JSONDecodeError,
    ) as error:
        raise RuntimeError(
            f"LLM call to {base} failed: {error}"
        ) from error
