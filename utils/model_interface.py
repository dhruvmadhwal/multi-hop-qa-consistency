from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

import os
from dotenv import load_dotenv
import openai
import httpx

try:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    HF_AVAILABLE = True
except Exception:
    HF_AVAILABLE = False

load_dotenv()  # Load environment variables from .env if present


class BaseModel(ABC):
    @abstractmethod
    def generate_answer(self, question: str, **kwargs) -> str:
        pass


class GPT4Model(BaseModel):
    def __init__(self, api_key: str, model_name: str = "gpt-4o"):
        self.client = openai.OpenAI(api_key=api_key)
        self.model_name = model_name

    def generate_answer(self, question: str, **kwargs) -> str:
        temperature = kwargs.get("temperature", 0.0)
        top_p = kwargs.get("top_p", 0.95)
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[{"role": "user", "content": question}],
            temperature=temperature,
            top_p=top_p
        )
        return response.choices[0].message.content


class LlamaModel(BaseModel):
    def __init__(self, model_name: str = "meta-llama/Llama-3.1-8B-Instruct", load_in_8bit: bool = True):
        self.model_name = model_name
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        model_load_kwargs = {"torch_dtype": torch.bfloat16, "device_map": "auto"}
        if load_in_8bit:
            quantization_config = BitsAndBytesConfig(load_in_8bit=True)
            model_load_kwargs["quantization_config"] = quantization_config
        self.model = AutoModelForCausalLM.from_pretrained(model_name, **model_load_kwargs)

    def generate_answer(self, question: str, **kwargs) -> str:
        temperature = kwargs.get("temperature", 0.0)
        top_p = kwargs.get("top_p", 0.95)
        top_k = kwargs.get("top_k", 64)
        formatted_prompt = f"<s>[INST] {question} [/INST]"
        inputs = self.tokenizer(formatted_prompt, return_tensors="pt").to(self.model.device)
        generation_kwargs = {
            "max_new_tokens": 256,
            "repetition_penalty": 1.2,
            "pad_token_id": self.tokenizer.eos_token_id,
            "eos_token_id": self.tokenizer.eos_token_id,
            "temperature": max(0.01, min(temperature, 1.0)),
            "do_sample": temperature > 0.0,
            "top_p": top_p,
            "top_k": top_k,
        }
        try:
            outputs = self.model.generate(**inputs, **generation_kwargs)
        except RuntimeError as e:
            if "CUDA error" in str(e):
                import torch as _torch
                _torch.cuda.empty_cache()
                try:
                    generation_kwargs.update({"temperature": 1.0, "do_sample": False, "top_p": None, "top_k": None})
                    outputs = self.model.generate(**inputs, **generation_kwargs)
                except RuntimeError as e2:
                    if "CUDA error" in str(e2):
                        return "Unable to generate answer due to CUDA error."
                    raise e2
            else:
                raise e
        full_response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        marker = "[/INST]"
        return full_response.split(marker, 1)[1].strip() if marker in full_response else full_response.strip()


class QwenModel(BaseModel):
    def __init__(self, model_name: str = "Qwen/Qwen3-8B", load_in_8bit: bool = True):
        self.model_name = model_name
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        model_load_kwargs = {"torch_dtype": torch.bfloat16, "device_map": "auto"}
        if load_in_8bit:
            quantization_config = BitsAndBytesConfig(load_in_8bit=True)
            model_load_kwargs["quantization_config"] = quantization_config
        self.model = AutoModelForCausalLM.from_pretrained(model_name, **model_load_kwargs)

    def generate_answer(self, question: str, **kwargs) -> str:
        temperature = kwargs.get("temperature", 0.0)
        top_p = kwargs.get("top_p", 0.95)
        top_k = kwargs.get("top_k", 64)
        user_prompt = question
        if not user_prompt.lstrip().startswith("/no_think"):
            user_prompt = f"/no_think\n\n{user_prompt}"
        messages = [
            {"role": "system", "content": "You are Qwen, created by Alibaba Cloud. You are a helpful assistant."},
            {"role": "user", "content": user_prompt}
        ]
        text = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        model_inputs = self.tokenizer([text], return_tensors="pt").to(self.model.device)
        generation_kwargs = {
            "max_new_tokens": 256,
            "repetition_penalty": 1.2,
            "pad_token_id": self.tokenizer.eos_token_id,
            "eos_token_id": self.tokenizer.eos_token_id,
            "temperature": max(0.01, min(temperature, 1.0)),
            "do_sample": temperature > 0.0,
            "top_p": top_p,
            "top_k": top_k,
        }
        try:
            generated_ids = self.model.generate(**model_inputs, **generation_kwargs)
        except RuntimeError as e:
            if "CUDA error" in str(e):
                import torch as _torch
                _torch.cuda.empty_cache()
                try:
                    generation_kwargs.update({"temperature": 1.0, "do_sample": False, "top_p": None, "top_k": None})
                    generated_ids = self.model.generate(**model_inputs, **generation_kwargs)
                except RuntimeError as e2:
                    if "CUDA error" in str(e2):
                        return "Unable to generate answer due to CUDA error."
                    raise e2
            else:
                raise e
        # Remove prompt portion
        generated_ids = [output_ids[len(input_ids):] for input_ids, output_ids in zip(model_inputs.input_ids, generated_ids)]
        response = self.tokenizer.batch_decode(generated_ids, skip_special_tokens=True)[0].strip()
        # Fix Qwen3 spacing if needed
        try:
            from .utils import fix_qwen3_spacing
            if "qwen3" in self.model_name.lower() or ("qwen" in self.model_name.lower() and "3" in self.model_name.lower()):
                response = fix_qwen3_spacing(response)
        except Exception:
            pass
        return response


class OLMoModel(BaseModel):
    def __init__(self, model_name: str = "allenai/OLMo-2-1124-7B", load_in_8bit: bool = True):
        self.model_name = model_name
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        model_load_kwargs = {"torch_dtype": torch.bfloat16, "device_map": "auto"}
        if load_in_8bit:
            quantization_config = BitsAndBytesConfig(load_in_8bit=True)
            model_load_kwargs["quantization_config"] = quantization_config
        self.model = AutoModelForCausalLM.from_pretrained(model_name, **model_load_kwargs)

    def generate_answer(self, question: str, **kwargs) -> str:
        temperature = kwargs.get("temperature", 0.0)
        top_p = kwargs.get("top_p", 0.95)
        top_k = kwargs.get("top_k", 64)
        formatted_prompt = f"User: {question}"
        inputs = self.tokenizer(formatted_prompt, return_tensors="pt").to(self.model.device)
        generation_kwargs = {
            "max_new_tokens": 256,
            "repetition_penalty": 1.2,
            "pad_token_id": self.tokenizer.eos_token_id,
            "eos_token_id": self.tokenizer.eos_token_id,
            "temperature": max(0.01, min(temperature, 1.0)),
            "do_sample": temperature > 0.0,
            "top_p": top_p,
            "top_k": top_k,
        }
        try:
            outputs = self.model.generate(**inputs, **generation_kwargs)
        except RuntimeError as e:
            if "CUDA error" in str(e):
                import torch as _torch
                _torch.cuda.empty_cache()
                try:
                    generation_kwargs.update({"do_sample": False})
                    outputs = self.model.generate(**inputs, **generation_kwargs)
                except RuntimeError as e2:
                    if "CUDA error" in str(e2):
                        return "Unable to generate answer due to CUDA error."
                    raise e2
            else:
                raise e
        full_response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        return full_response.replace(formatted_prompt, "").strip()


class GemmaModel(BaseModel):
    def __init__(self, model_name: str = "google/gemma-3-4b-it", load_in_8bit: bool = True):
        self.model_name = model_name
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        model_load_kwargs = {"torch_dtype": torch.bfloat16, "device_map": "auto"}
        if load_in_8bit:
            quantization_config = BitsAndBytesConfig(load_in_8bit=True)
            model_load_kwargs["quantization_config"] = quantization_config
        self.model = AutoModelForCausalLM.from_pretrained(model_name, **model_load_kwargs)

    def generate_answer(self, question: str, **kwargs) -> str:
        temperature = kwargs.get("temperature", 0.0)
        top_p = kwargs.get("top_p", 0.95)
        top_k = kwargs.get("top_k", 64)
        messages = [{"role": "user", "content": question}]
        formatted_prompt = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = self.tokenizer(formatted_prompt, return_tensors="pt").to(self.model.device)
        generation_kwargs = {
            "max_new_tokens": 256,
            "repetition_penalty": 1.2,
            "pad_token_id": self.tokenizer.eos_token_id,
            "eos_token_id": self.tokenizer.eos_token_id,
            "temperature": max(0.01, min(temperature, 1.0)),
            "do_sample": temperature > 0.0,
            "top_p": top_p,
            "top_k": top_k,
        }
        try:
            outputs = self.model.generate(**inputs, **generation_kwargs)
        except RuntimeError as e:
            if "CUDA error" in str(e):
                import torch as _torch
                _torch.cuda.empty_cache()
                try:
                    generation_kwargs.update({"do_sample": False})
                    outputs = self.model.generate(**inputs, **generation_kwargs)
                except RuntimeError as e2:
                    if "CUDA error" in str(e2):
                        return "Unable to generate answer due to CUDA error."
                    raise e2
            else:
                raise e
        full_response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        marker = "<start_of_turn>model\n"
        return full_response.split(marker, 1)[1].strip() if marker in full_response else full_response.strip()


class GeminiVertexModel(BaseModel):
    def __init__(self, model_name: str = "google/gemini-2.5-flash", max_retries: int = 3):
        from google.auth import default
        from google.auth.transport.requests import Request

        self.model_name = model_name
        self._request = Request()
        self.max_retries = max(1, max_retries)
        self.default_max_tokens = int(os.environ.get("VERTEX_MAX_TOKENS", "1024"))
        location = os.environ.get("VERTEX_LOCATION", os.environ.get("GOOGLE_CLOUD_REGION", "global"))
        project_id = os.environ.get("VERTEX_PROJECT_ID", os.environ.get("GOOGLE_CLOUD_PROJECT", ""))
        if not project_id:
            raise RuntimeError("Set VERTEX_PROJECT_ID or GOOGLE_CLOUD_PROJECT for GeminiVertexModel.")
        cred_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
        if cred_path:
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = cred_path
        credentials, _ = default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
        self.credentials = credentials
        self.base_url = f"https://aiplatform.googleapis.com/v1/projects/{project_id}/locations/{location}/endpoints/openapi"
        self.client = None
        self._refresh_client()

    def _refresh_client(self) -> None:
        self.credentials.refresh(self._request)
        self.client = openai.OpenAI(base_url=self.base_url, api_key=self.credentials.token)

    def _ensure_client(self) -> None:
        if not self.credentials.valid or self.credentials.expired:
            self._refresh_client()

    def _build_messages(self, question: str, kwargs: Dict[str, Any]) -> List[Dict[str, str]]:
        if "messages" in kwargs and kwargs["messages"]:
            return kwargs["messages"]

        system_prompt = kwargs.get("system")
        user_content = kwargs.get("user") or question

        messages: List[Dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": user_content})
        return messages

    @staticmethod
    def _extract_text(message: Any) -> str:
        if not message:
            return ""
        content = getattr(message, "content", "")
        if isinstance(content, list):
            parts: List[str] = []
            for item in content:
                if isinstance(item, dict):
                    parts.append(item.get("text", "") or "")
                else:
                    text = getattr(item, "text", None)
                    parts.append(text or str(item))
            return "".join(parts).strip()
        if isinstance(content, str):
            return content.strip()
        return str(content or "").strip()

    def generate_answer(self, question: str, **kwargs) -> str:
        last_error: Optional[Exception] = None
        text: str = ""
        for attempt in range(1, self.max_retries + 1):
            try:
                self._ensure_client()
                temperature = max(0.0, kwargs.get("temperature", 0.2))
                max_tokens = (
                    kwargs.get("max_new_tokens")
                    or kwargs.get("max_tokens")
                    or self.default_max_tokens
                )
                messages = self._build_messages(question, kwargs)

                top_p = kwargs.get("top_p", 0.95)
                top_k = kwargs.get("top_k", 64)
                extra_body = {}
                if top_k is not None:
                    extra_body["top_k"] = top_k
                
                response = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    temperature=max(0.0, temperature),
                    top_p=top_p,
                    max_tokens=max_tokens,
                    stop=kwargs.get("stop"),
                    extra_body=extra_body if extra_body else None,
                )
                message = response.choices[0].message if response.choices else None
                text = self._extract_text(message)
                if text:
                    return text
                print(f"⚠️  Gemini empty response (attempt {attempt}/{self.max_retries}). Retrying...")
            except Exception as exc:
                last_error = exc
                print(f"⚠️  Gemini API error (attempt {attempt}/{self.max_retries}): {exc}")
                self._refresh_client()
        if last_error:
            print(f"⚠️  Gemini exhausted retries: {last_error}")
        return text


class HFChatModel(BaseModel):
    def __init__(self, model_name: str, cache_dir: Optional[str] = None):
        if not HF_AVAILABLE:
            raise ImportError("Transformers not available. Install transformers + torch.")
        self.model_name = model_name
        
        # Use cache_dir from env if not provided
        if cache_dir is None:
            cache_dir = os.environ.get("HF_CACHE_DIR", "/mnt/shared/shared_hf_home/hub")
        
        self.tokenizer = AutoTokenizer.from_pretrained(
            model_name,
            trust_remote_code=True,
            cache_dir=cache_dir
        )
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        
        load_args: dict[str, Any] = {
            "torch_dtype": torch.bfloat16,
            "device_map": "auto",
            "trust_remote_code": True,
            "cache_dir": cache_dir
        }
        try:
            load_args["quantization_config"] = BitsAndBytesConfig(load_in_8bit=True)
        except Exception:
            pass
        self.model = AutoModelForCausalLM.from_pretrained(model_name, **load_args)

    def apply_chat_template(self, user: str, system: Optional[str] = None) -> str:
        messages: List[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": user})
        try:
            return self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        except Exception:
            prefix = (system + "\n\n") if system else ""
            return prefix + user

    def generate_answer(self, question: str, **kwargs) -> str:
        """Generate answer using HuggingFace model.
        
        Args:
            question: The question/prompt text (can be user message only)
            **kwargs: Optional parameters
                - system: System prompt/instructions
                - temperature: Sampling temperature (default: 0.0)
                - top_p: Nucleus sampling parameter (default: 0.95)
                - top_k: Top-k sampling parameter (default: 64)
                - max_new_tokens: Maximum tokens to generate (default: 512)
        """
        system = kwargs.get("system")
        temperature = kwargs.get("temperature", 0.0)
        top_p = kwargs.get("top_p", 0.95)
        top_k = kwargs.get("top_k", 64)
        max_new_tokens = kwargs.get("max_new_tokens", 512)
        
        # Apply chat template with system prompt if provided
        prompt = self.apply_chat_template(question, system)
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
        
        # Ensure temperature is valid (slightly above 0 for stability)
        if temperature <= 0.0:
            temperature = 0.01
        temperature = max(0.01, min(temperature, 1.0))
        
        gen_kwargs = {
            "max_new_tokens": max_new_tokens,
            "repetition_penalty": kwargs.get("repetition_penalty", 1.2),
            "pad_token_id": self.tokenizer.eos_token_id,
            "eos_token_id": self.tokenizer.eos_token_id,
            "temperature": temperature,
            "do_sample": temperature > 0.01,
            "top_p": top_p,
            "top_k": top_k,
        }
        
        try:
            outputs = self.model.generate(**inputs, **gen_kwargs)
        except RuntimeError as e:
            if "CUDA error" in str(e) or "out of memory" in str(e).lower():
                print(f"⚠️  CUDA error, attempting recovery...")
                import torch
                torch.cuda.empty_cache()
                try:
                    # Retry with reduced batch or no sampling
                    gen_kwargs["do_sample"] = False
                    outputs = self.model.generate(**inputs, **gen_kwargs)
                except RuntimeError as e2:
                    print(f"⚠️  HuggingFace generation error: {e2}")
                    return "Error: Unable to generate answer"
            else:
                raise e
        
        # Decode and extract only the generated portion
        generated_ids = outputs[0][len(inputs["input_ids"][0]):]
        text = self.tokenizer.decode(generated_ids, skip_special_tokens=True).strip()
        
        # Clean thinking tags if present
        import re
        text = re.sub(r'<think>.*?</think>\s*', '', text, flags=re.DOTALL)
        text = re.sub(r'<thinking>.*?</thinking>\s*', '', text, flags=re.DOTALL)
        text = re.sub(r'\n\s*\n', '\n', text)
        
        return text.strip()

class VLLMModel(BaseModel):
    """Wrapper that talks to a vLLM OpenAI-compatible server."""

    def __init__(
        self,
        model_name: str,
        *,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        default_headers: Optional[Dict[str, str]] = None,
        disable_thinking: bool = True,
        tensor_parallel_size: int = 1,
        **_: Any,
    ):
        del tensor_parallel_size  # kept for backwards compatibility with callers
        self.model_name = model_name
        self.base_url = (
            base_url
            or os.environ.get("VLLM_BASE_URL")
            or os.environ.get("OPENAI_BASE_URL")
            or "http://localhost:8000/v1"
        )
        self.api_key = api_key or os.environ.get("VLLM_API_KEY") or os.environ.get("OPENAI_API_KEY") or "EMPTY"
        self.disable_thinking = disable_thinking
        # Set a generous timeout for large model inference (10 minutes for long generations)
        timeout = httpx.Timeout(600.0, connect=60.0)
        # Disable HTTP/2 to avoid hanging with vLLM servers (use HTTP/1.1 only)
        http_client = httpx.Client(timeout=timeout, http2=False)
        self.client = openai.OpenAI(
            base_url=self.base_url, 
            api_key=self.api_key, 
            default_headers=default_headers,
            http_client=http_client
        )

    def _is_qwen(self) -> bool:
        lower = self.model_name.lower()
        return "qwen" in lower and "3" in lower

    def _supports_thinking_flag(self) -> bool:
        """Return True for Qwen variants that support chat_template_kwargs.enable_thinking.

        Known to be supported by Qwen3 and Qwen2.5 series when served via vLLM.
        """
        lower = self.model_name.lower()
        return ("qwen" in lower) and ("3" in lower or "2.5" in lower)

    def _needs_qwen_spacing_fix(self) -> bool:
        """Qwen3 specific spacing artifact observed with some vLLM versions.

        Keep the fix scoped to Qwen3 to avoid over-correcting other models.
        """
        lower = self.model_name.lower()
        return "qwen3" in lower

    def _build_messages(self, question: str, kwargs: Dict[str, Any]) -> List[Dict[str, str]]:
        if "messages" in kwargs and kwargs["messages"]:
            return kwargs["messages"]

        system_prompt = kwargs.get("system")
        user_content = kwargs.get("user") or question

        messages: List[Dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": user_content})
        return messages

    def _build_extra_body(self, kwargs: Dict[str, Any]) -> Dict[str, Any]:
        extra_body = dict(kwargs.get("extra_body", {}))

        top_k = kwargs.get("top_k", 64)
        if top_k is not None:
            extra_body.setdefault("top_k", top_k)

        repetition_penalty = kwargs.get("repetition_penalty", 1.2)
        if repetition_penalty is not None:
            extra_body.setdefault("repetition_penalty", repetition_penalty)

        presence_penalty = kwargs.get("presence_penalty")
        if presence_penalty is not None:
            extra_body.setdefault("presence_penalty", presence_penalty)

        frequency_penalty = kwargs.get("frequency_penalty")
        if frequency_penalty is not None:
            extra_body.setdefault("frequency_penalty", frequency_penalty)

        if self._supports_thinking_flag() and self.disable_thinking:
            chat_kwargs = dict(extra_body.get("chat_template_kwargs", {}))
            chat_kwargs.setdefault("enable_thinking", False)
            extra_body["chat_template_kwargs"] = chat_kwargs

        return extra_body

    def generate_answer(self, question: str, **kwargs) -> str:
        temperature = max(0.0, kwargs.get("temperature", 0.0))
        max_tokens = kwargs.get("max_new_tokens", kwargs.get("max_tokens", 256))

        prompt_override = kwargs.get("prompt")
        if prompt_override is not None:
            if isinstance(prompt_override, str):
                messages = [{"role": "user", "content": prompt_override}]
            else:
                messages = prompt_override
        else:
            messages = self._build_messages(question, kwargs)
        extra_body = self._build_extra_body(kwargs)

        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=messages,
            temperature=max(0.01, min(temperature, 2.0)),
            top_p=kwargs.get("top_p", 0.95),
            max_tokens=max_tokens,
            stop=kwargs.get("stop"),
            extra_body=extra_body or None,
        )

        result = response.choices[0].message.content or ""
        try:
            from .utils import fix_qwen3_spacing
            if self._needs_qwen_spacing_fix():
                result = fix_qwen3_spacing(result)
        except Exception:
            pass
        return result.strip()


def get_model(model_choice: str, model_name: Optional[str] = None) -> BaseModel:
    mc = (model_choice or "gemini").lower()
    if mc == "gemini":
        return GeminiVertexModel(model_name or "google/gemini-2.5-flash")
    if mc in ("qwen", "llama", "gemma", "mistral", "olmo"):
        name = model_name or {
            "qwen": "Qwen/Qwen3-8B",
            "llama": "meta-llama/Llama-3.1-8B-Instruct",
            "gemma": "google/gemma-3-4b-it",
            "mistral": "mistralai/Mistral-7B-Instruct-v0.3",
            "olmo": "allenai/OLMo-2-1124-7B",
        }[mc]
        return HFChatModel(name)
    raise ValueError(f"Unknown model_choice: {model_choice}")


class VertexModel(BaseModel):
    def __init__(self, model_name: str = "google/gemini-2.5-flash", max_retries: int = 3):
        from google.auth import default
        from google.auth.transport.requests import Request

        self.model_name = model_name
        self._request = Request()
        self.max_retries = max(1, max_retries)
        location = os.environ.get("VERTEX_LOCATION", os.environ.get("GOOGLE_CLOUD_REGION", "global"))
        project_id = os.environ.get("VERTEX_PROJECT_ID", os.environ.get("GOOGLE_CLOUD_PROJECT", ""))
        if not project_id:
            raise RuntimeError("Set VERTEX_PROJECT_ID or GOOGLE_CLOUD_PROJECT for GeminiVertexModel.")
        cred_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
        if cred_path:
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = cred_path
        credentials, _ = default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
        self.credentials = credentials
        self.base_url = f"https://aiplatform.googleapis.com/v1/projects/{project_id}/locations/{location}/endpoints/openapi"
        self.client = None
        self._refresh_client()

    def _refresh_client(self) -> None:
        self.credentials.refresh(self._request)
        # Set a generous timeout for Vertex API calls (10 minutes)
        timeout = httpx.Timeout(600.0, connect=60.0)
        self.client = openai.OpenAI(base_url=self.base_url, api_key=self.credentials.token, timeout=timeout)

    def _ensure_client(self) -> None:
        if not self.credentials.valid or self.credentials.expired:
            self._refresh_client()

    def _build_messages(self, question: str, kwargs: Dict[str, Any]) -> List[Dict[str, str]]:
        if "messages" in kwargs and kwargs["messages"]:
            return kwargs["messages"]

        system_prompt = kwargs.get("system")
        user_content = kwargs.get("user") or question

        messages: List[Dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": user_content})
        return messages

    @staticmethod
    def _extract_text(message: Any) -> str:
        if not message:
            return ""
        content = getattr(message, "content", "")
        if isinstance(content, list):
            parts: List[str] = []
            for item in content:
                if isinstance(item, dict):
                    parts.append(item.get("text", "") or "")
                else:
                    text = getattr(item, "text", None)
                    parts.append(text or str(item))
            return "".join(parts).strip()
        if isinstance(content, str):
            return content.strip()
        return str(content or "").strip()

    def generate_answer(self, question: str, **kwargs) -> str:
        """Generate answer using Gemini Vertex AI.
        
        Args:
            question: The question/prompt text (can be user message only)
            **kwargs: Optional parameters
                - system: System prompt/instructions
                - temperature: Sampling temperature (default: 0.0)
                - top_p: Nucleus sampling parameter (default: 0.95)
                - top_k: Top-k sampling parameter (default: 64)
                - max_new_tokens: Maximum tokens to generate (default: 512)
        """
        last_error: Optional[Exception] = None
        text: str = ""
        
        # Extract parameters with defaults
        temperature = kwargs.get("temperature", 0.0)
        top_p = kwargs.get("top_p", 0.95)
        top_k = kwargs.get("top_k", 64)
        max_tokens = kwargs.get("max_new_tokens", kwargs.get("max_tokens", 512))
        
        for attempt in range(1, self.max_retries + 1):
            try:
                self._ensure_client()
                messages = self._build_messages(question, kwargs)

                # Build extra_body with top_k
                extra_body = {}
                if top_k is not None:
                    extra_body["top_k"] = top_k

                response = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    temperature=max(0.0, temperature),
                    top_p=top_p,
                    max_tokens=max_tokens,
                    stop=kwargs.get("stop"),
                    extra_body=extra_body if extra_body else None,
                )
                message = response.choices[0].message if response.choices else None
                text = self._extract_text(message)
                if text:
                    # Clean thinking tags if present
                    import re
                    text = re.sub(r'<think>.*?</think>\s*', '', text, flags=re.DOTALL)
                    text = re.sub(r'<thinking>.*?</thinking>\s*', '', text, flags=re.DOTALL)
                    text = re.sub(r'\n\s*\n', '\n', text)
                    return text.strip()
                print(f"⚠️  Gemini empty response (attempt {attempt}/{self.max_retries}). Retrying...")
            except Exception as exc:
                last_error = exc
                print(f"⚠️  Gemini API error (attempt {attempt}/{self.max_retries}): {exc}")
                self._refresh_client()
        if last_error:
            print(f"⚠️  Gemini exhausted retries: {last_error}")
        return text


# Backwards compatibility alias for modules that expect GeminiModel
GeminiModel = GeminiVertexModel