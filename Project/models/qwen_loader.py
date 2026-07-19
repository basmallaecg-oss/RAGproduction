"""
Phase 4 — Qwen Model Loader.

Auto-detects available GPU and loads Qwen3-Instruct models with optional
4-bit / 8-bit quantization via bitsandbytes.  Falls back gracefully to CPU.

Supported models:
  Qwen/Qwen3-4B-Instruct
  Qwen/Qwen3-8B-Instruct
  Qwen/Qwen3-14B-Instruct
"""

import logging
from typing import Optional

import config

logger = logging.getLogger(__name__)


class QwenModel:
    """
    HuggingFace-based loader for Qwen3-Instruct models.

    Heavy imports (torch, transformers) are deferred to first use so the
    rest of the app can import this module without requiring a GPU runtime.
    """

    def __init__(
        self,
        model_name: str,
        quantization: Optional[str] = None,
        device: Optional[str] = None,
    ):
        if model_name not in config.LLM_MODELS:
            raise ValueError(f"Unknown model: {model_name}")
        if config.LLM_MODELS[model_name]["provider"] != "qwen":
            raise ValueError(f"'{model_name}' is not a Qwen model")

        self.model_name = model_name
        self.quantization = (quantization or config.QWEN_QUANTIZATION or "").lower() or None
        self.device = device or self._detect_device()

        self.model = None
        self.tokenizer = None
        self._load()

    # ──────────────────────────────────────────────────────────────────────────
    # Device & quantization
    # ──────────────────────────────────────────────────────────────────────────

    @staticmethod
    def _detect_device() -> str:
        import torch

        raw = config.QWEN_DEVICE.lower()
        if raw != "auto":
            return raw

        if torch.cuda.is_available():
            name = torch.cuda.get_device_name(0)
            logger.info(f"CUDA GPU detected: {name}")
            return "cuda"
        if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            logger.info("Apple MPS detected")
            return "mps"

        logger.info("No GPU detected — using CPU (inference will be slow for large models)")
        return "cpu"

    def _quantization_config(self):
        if self.quantization is None:
            return None
        if self.device not in ("cuda",):
            logger.warning(
                f"Quantization requested but device={self.device}. "
                "bitsandbytes requires CUDA. Skipping quantization."
            )
            return None

        try:
            from transformers import BitsAndBytesConfig
            import torch
        except ImportError as exc:
            logger.error(f"Cannot import bitsandbytes: {exc}")
            return None

        if self.quantization == "4bit":
            logger.info("Using 4-bit NF4 quantization")
            return BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_compute_dtype=torch.float16,
                bnb_4bit_use_double_quant=True,
            )
        if self.quantization == "8bit":
            logger.info("Using 8-bit quantization")
            return BitsAndBytesConfig(load_in_8bit=True)

        logger.warning(f"Unknown quantization '{self.quantization}'. Skipping.")
        return None

    # ──────────────────────────────────────────────────────────────────────────
    # Model loading
    # ──────────────────────────────────────────────────────────────────────────

    def _load(self) -> None:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        logger.info(
            f"Loading Qwen model: {self.model_name} | "
            f"device={self.device} | quantization={self.quantization or 'none'}"
        )

        self.tokenizer = AutoTokenizer.from_pretrained(
            self.model_name,
            trust_remote_code=True,
        )

        quant_cfg = self._quantization_config()

        model_kwargs: dict = {
            "trust_remote_code": True,
            "torch_dtype": (
                torch.float16 if self.device in ("cuda", "mps") else torch.float32
            ),
        }

        if quant_cfg is not None:
            model_kwargs["quantization_config"] = quant_cfg
            model_kwargs["device_map"] = "auto"
        elif self.device == "cuda":
            model_kwargs["device_map"] = "auto"
        elif self.device == "mps":
            model_kwargs["device_map"] = {"": "mps"}

        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_name, **model_kwargs
        )

        if self.device == "cpu" and quant_cfg is None:
            self.model = self.model.to("cpu")

        self.model.eval()
        logger.info(
            f"Qwen model loaded — "
            f"params≈{sum(p.numel() for p in self.model.parameters()) / 1e9:.1f}B"
        )

    # ──────────────────────────────────────────────────────────────────────────
    # Inference
    # ──────────────────────────────────────────────────────────────────────────

    def generate_response(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        max_new_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> dict:
        """
        Generate a response using the Qwen model.

        Returns:
            {
                "answer": str,
                "model": str,
                "usage": {"prompt_tokens": int, "completion_tokens": int, "total_tokens": int}
            }
        """
        import torch

        max_new_tokens = max_new_tokens or config.QWEN_MAX_NEW_TOKENS
        temperature = temperature if temperature is not None else config.QWEN_TEMPERATURE

        messages = []
        if system_message:
            messages.append({"role": "system", "content": system_message})
        messages.append({"role": "user", "content": prompt})

        text = self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=config.QWEN_ENABLE_THINKING,
        )

        inputs = self.tokenizer([text], return_tensors="pt")
        prompt_tokens = inputs["input_ids"].shape[1]

        if self.device == "cuda":
            inputs = {k: v.to("cuda") for k, v in inputs.items()}
        elif self.device == "mps":
            inputs = {k: v.to("mps") for k, v in inputs.items()}

        gen_kwargs: dict = {
            "max_new_tokens": max_new_tokens,
            "pad_token_id": self.tokenizer.eos_token_id,
        }

        if temperature > 0:
            gen_kwargs.update({"do_sample": True, "temperature": temperature})
        else:
            gen_kwargs["do_sample"] = False

        with torch.no_grad():
            output_ids = self.model.generate(**inputs, **gen_kwargs)

        generated_ids = output_ids[0][prompt_tokens:]
        answer = self.tokenizer.decode(generated_ids, skip_special_tokens=True).strip()

        completion_tokens = len(generated_ids)

        return {
            "answer": answer,
            "model": self.model_name,
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            },
        }

    def generate_answer(
        self, prompt: str, system_message: Optional[str] = None
    ) -> dict:
        """Alias matching the generator interface."""
        return self.generate_response(prompt=prompt, system_message=system_message)

    def __repr__(self) -> str:
        return (
            f"QwenModel(name={self.model_name!r}, "
            f"device={self.device!r}, quantization={self.quantization!r})"
        )


# ─── Device probe helper (usable without loading a model) ─────────────────────

def detect_available_gpu() -> dict:
    """
    Return info about available compute devices without loading a model.
    Useful for the /health and /models endpoints.
    """
    info: dict = {"cuda": False, "mps": False, "device": "cpu"}
    try:
        import torch

        info["cuda"] = torch.cuda.is_available()
        if info["cuda"]:
            info["cuda_device_name"] = torch.cuda.get_device_name(0)
            info["cuda_memory_gb"] = round(
                torch.cuda.get_device_properties(0).total_memory / 1e9, 1
            )
        info["mps"] = getattr(torch.backends, "mps", None) is not None and torch.backends.mps.is_available()
        if info["cuda"]:
            info["device"] = "cuda"
        elif info["mps"]:
            info["device"] = "mps"
    except ImportError:
        pass
    return info
