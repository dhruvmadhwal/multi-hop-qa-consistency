from abc import ABC, abstractmethod
from typing import Any, List, Optional

import os
from dotenv import load_dotenv
import openai

try:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    HF_AVAILABLE = True
except Exception:
    HF_AVAILABLE = False

try:
    from vllm import LLM, SamplingParams
    VLLM_AVAILABLE = True
except Exception:
    VLLM_AVAILABLE = False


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
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[{"role": "user", "content": question}],
            temperature=temperature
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
        temperature = kwargs.get("temperature", 0.2)
        formatted_prompt = f"<s>[INST] {question} [/INST]"
        inputs = self.tokenizer(formatted_prompt, return_tensors="pt").to(self.model.device)
        generation_kwargs = {
            "max_new_tokens": 256,
            "repetition_penalty": 1.2,
            "pad_token_id": self.tokenizer.eos_token_id,
            "eos_token_id": self.tokenizer.eos_token_id,
            "temperature": max(0.01, min(temperature, 1.0)),
            "do_sample": temperature > 0.0,
            "top_p": 0.9,
            "top_k": 50,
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
        temperature = kwargs.get("temperature", 0.2)
        messages = [
            {"role": "system", "content": "You are Qwen, created by Alibaba Cloud. You are a helpful assistant."},
            {"role": "user", "content": f"{question}\n\n/no_think"}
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
            "top_p": 0.9,
            "top_k": 50,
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
        temperature = kwargs.get("temperature", 0.2)
        formatted_prompt = f"User: {question}"
        inputs = self.tokenizer(formatted_prompt, return_tensors="pt").to(self.model.device)
        generation_kwargs = {
            "max_new_tokens": 256,
            "repetition_penalty": 1.2,
            "pad_token_id": self.tokenizer.eos_token_id,
            "eos_token_id": self.tokenizer.eos_token_id,
            "temperature": max(0.01, min(temperature, 1.0)),
            "do_sample": temperature > 0.0,
            "top_p": 0.9,
            "top_k": 50,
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
        temperature = kwargs.get("temperature", 0.2)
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
            "top_p": 0.9,
            "top_k": 50,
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
    def __init__(self, model_name: str = "google/gemini-2.5-flash"):
        from google.auth import default
        from google.auth.transport.requests import Request
        self.model_name = model_name
        location = os.environ.get("VERTEX_LOCATION", os.environ.get("GOOGLE_CLOUD_REGION", "global"))
        project_id = os.environ.get("VERTEX_PROJECT_ID", os.environ.get("GOOGLE_CLOUD_PROJECT", ""))
        cred_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
        if cred_path:
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = cred_path
        credentials, _ = default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
        credentials.refresh(Request())
        self.client = openai.OpenAI(
            base_url=f"https://aiplatform.googleapis.com/v1/projects/{project_id}/locations/{location}/endpoints/openapi",
            api_key=credentials.token
        )

    def generate_answer(self, question: str, **kwargs) -> str:
        temperature = kwargs.get("temperature", 0.3)
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": question}],
                temperature=temperature,
                top_p=0.95
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"⚠️  Gemini API error: {e}")
            return f"Unable to generate answer: {str(e)}"


class HFChatModel(BaseModel):
    def __init__(self, model_name: str):
        if not HF_AVAILABLE:
            raise ImportError("Transformers not available. Install transformers + torch.")
        self.model_name = model_name
        self.tokenizer = AutoModelForCausalLM if False else AutoTokenizer.from_pretrained(model_name)
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        load_args: dict[str, Any] = {"torch_dtype": torch.bfloat16, "device_map": "auto"}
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
            return f"{system + '\n\n' if system else ''}{user}"

    def generate_answer(self, question: str, **kwargs) -> str:
        system = kwargs.get("system")
        temperature = max(0.01, min(kwargs.get("temperature", 0.2), 1.0))
        prompt = self.apply_chat_template(question, system)
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
        gen_kwargs = {
            "max_new_tokens": kwargs.get("max_new_tokens", 256),
            "repetition_penalty": kwargs.get("repetition_penalty", 1.2),
            "pad_token_id": self.tokenizer.eos_token_id,
            "eos_token_id": self.tokenizer.eos_token_id,
            "temperature": temperature,
            "do_sample": temperature > 0.0,
            "top_p": kwargs.get("top_p", 0.9),
            "top_k": kwargs.get("top_k", 50),
        }
        outputs = self.model.generate(**inputs, **gen_kwargs)
        text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        return text.strip()


if VLLM_AVAILABLE:
    class VLLMModel(BaseModel):
        def __init__(self, model_name: str, tensor_parallel_size: int = 1, **kwargs):
            if "OLMo" in model_name:
                max_model_len = 4096
            else:
                max_model_len = 8192
            self.llm = LLM(model=model_name, max_model_len=max_model_len, gpu_memory_utilization=0.8,
                           tensor_parallel_size=tensor_parallel_size,
                           distributed_executor_backend="mp" if tensor_parallel_size > 1 else None,
                           dtype="bfloat16", **kwargs)
            self.model_name = model_name
            self.tokenizer = self.llm.get_tokenizer()

        def generate_answer(self, question: str, **kwargs) -> str:
            temperature = kwargs.get("temperature", 0.2)
            sampling_params = SamplingParams(
                temperature=max(0.01, min(temperature, 1.0)),
                top_p=kwargs.get("top_p", 0.9),
                top_k=kwargs.get("top_k", 50),
                max_tokens=kwargs.get("max_new_tokens", 256),
                repetition_penalty=kwargs.get("repetition_penalty", 1.2)
            )
            if "OLMo" in self.model_name:
                formatted_prompt = f"User: {question}"
            else:
                if "Llama-3" in self.model_name:
                    messages = [{"role": "user", "content": question}]
                elif "Qwen" in self.model_name:
                    messages = [
                        {"role": "system", "content": "You are Qwen, created by Alibaba Cloud. You are a helpful assistant."},
                        {"role": "user", "content": f"{question}\n\n/no_think"}
                    ]
                elif any(k in self.model_name for k in ["gemma", "Mistral"]):
                    messages = [{"role": "user", "content": question}]
                else:
                    messages = [{"role": "user", "content": question}]
                formatted_prompt = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            outputs = self.llm.generate([formatted_prompt], sampling_params)
            result = outputs[0].outputs[0].text.strip()
            try:
                from .utils import fix_qwen3_spacing
                if "qwen3" in self.model_name.lower() or ("qwen" in self.model_name.lower() and "3" in self.model_name.lower()):
                    result = fix_qwen3_spacing(result)
            except Exception:
                pass
            return result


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
