from typing import Dict, List, Optional, Any
from datasets import load_dataset
import fanoutqa
from fanoutqa.models import DevQuestion, DevSubquestion, TestQuestion
import json
import os

# Helper function from the original implementation for FanoutQA
def _convert_fanoutqa_answer_to_string(answer: Any) -> Optional[str]:
    """Converts FanoutQA answer types to a string representation."""
    if answer is None:
        return None
    if isinstance(answer, (str, int, float, bool)):
        return str(answer)
    try:
        return json.dumps(answer)
    except TypeError:
        return str(answer)

# --- New Loader Implementations ---

class MintakaLoader:
    def load_dataset(self, split="train"):
        # Mintaka uses 'validation' for its dev split, and requires trust_remote_code.
        hf_split = "validation" if split == "dev" else split
        data = load_dataset("AmazonScience/mintaka", split=hf_split, trust_remote_code=True)
        self.dataset = list(data)
    def get_question(self, ex): return ex.get("question", "")
    def get_answer(self, ex):
        ans = ex.get("answerText", "") or ex.get("answer", "")
        return ans if isinstance(ans, str) else str(ans)
    def get_id(self, ex): return ex.get("id", "")
    def get_context(self, ex): return None

class CragLoader:
    HF_ID     = "Quivr/CRAG"            # public mirror
    HF_CONFIG = "crag_task_1_and_2"     # full 2 706-row dump

    def load_dataset(self, split: str = "train") -> None:
        # Public dump has ONE split called "train".
        hf_split = "train" if split in ("train", "dev") else split
        self.dataset: List[Dict[str, Any]] = list(
            load_dataset(self.HF_ID, self.HF_CONFIG, split=hf_split)
        )

    # ---- mandatory hooks for UnifiedDataLoader -------------------------
    def get_question(self, ex: Dict[str, Any]) -> str:
        return ex.get("query", "")               # main question text

    def get_answer(self, ex: Dict[str, Any]) -> str:
        return str(ex.get("answer", "")).strip() # short gold answer

    def get_id(self, ex: Dict[str, Any]) -> str:
        return (
            ex.get("interaction_id")             # canonical unique key
            or str(hash(ex.get("query", "")))    # fallback hash
        )

    def get_context(self, ex: Dict[str, Any]) -> Optional[str]:
        return None                              # <-- NO RAG CONTEXT

class FramesLoader:
    def load_dataset(self, split="dev"):
        # The HF dataset only has a 'test' split; treat 'dev' as alias for test
        hf_split = "test" if split == "dev" else split
        data = load_dataset("google/frames-benchmark", split=hf_split)
        self.dataset = list(data)
    def get_question(self, ex): return ex["Prompt"]
    def get_answer(self, ex): return str(ex["Answer"]).strip()
    def get_id(self, ex): 
        # Use the index column if present
        return str(ex.get("Unnamed: 0", "")) or str(ex.get("task_id", ""))
    def get_context(self, ex):
        # Per instructions, disable context to avoid formatting errors and focus on non-retrieval consistency.
        return None

class HotpotLoader:
    def load_dataset(self, split="dev"):
        # Use "validation" for the dev split
        hf_split = "validation" if split == "dev" else split
        data = load_dataset("hotpot_qa", "distractor", split=hf_split, trust_remote_code=True)
        self.dataset = list(data)
    def get_question(self, ex): return ex["question"]
    def get_answer(self, ex): return str(ex["answer"]).strip()
    def get_id(self, ex): return str(ex.get("id", ex.get("_id", "")))
    def get_context(self, ex):
        # Return a list of (title, text) tuples for the prompt formatter
        ctx = ex.get("context", {})
        titles = ctx.get("title", [])
        sentences = ctx.get("sentences", [])
        
        tuples = []
        for title, sents in zip(titles, sentences):
            text = " ".join(sents)
            tuples.append((title, text))
            
        return tuples if tuples else None

class Gsm8kLoader:
    def load_dataset(self, split="train"):
        # GSM8K 'main' config has 'train' and 'test'. Map 'dev' to 'test'.
        hf_split = "test" if split == "dev" else split
        data = load_dataset("openai/gsm8k", "main", split=hf_split)
        self.dataset = list(data)
    def get_question(self, ex): return ex["question"]
    def get_answer(self, ex):
        # The answer field contains a solution ending with '#### <number>'
        answer_str = ex["answer"]
        final = answer_str.split("####")[-1].strip()
        return final
    def get_id(self, ex):
        # HuggingFace dataset has an 'index' automatically or use hash
        return str(ex.get("index", "")) or str(hash(ex["question"]))
    def get_context(self, ex): return None  # no additional context

class AquaRatLoader:
    def load_dataset(self, split="train"):
        # AQUA-RAT has a 'validation' split. Map 'dev' to it.
        hf_split = "validation" if split == "dev" else split
        data = load_dataset("deepmind/aqua_rat", split=hf_split)
        self.dataset = list(data)
    def get_question(self, ex): return ex["question"]
    def get_answer(self, ex):
        # Find the option text corresponding to the correct letter
        correct = ex["correct"]
        for opt in ex["options"]:
            if opt.startswith(correct + ")"):
                return opt.split(")", 1)[1].strip()
        return ""
    def get_id(self, ex): return str(ex.get("id", ""))
    def get_context(self, ex): return None

class MbppLoader:
    def load_dataset(self, split="test"):
        # MBPP only has a 'test' split. Map 'dev' to it.
        hf_split = "test" if split == "dev" else split
        data = load_dataset("Muennighoff/mbpp", split=hf_split, trust_remote_code=True)
        self.dataset = list(data)
    def get_question(self, ex): return ex["text"]
    def get_answer(self, ex): return ex["code"]
    def get_id(self, ex): return str(ex["task_id"])
    def get_context(self, ex): return None

class HumanEvalLoader:
    def load_dataset(self, split="test"):
        # HumanEval only has a 'test' split. Map 'dev' to it.
        hf_split = "test" if split == "dev" else split
        data = load_dataset("openai/openai_humaneval", split=hf_split)
        self.dataset = list(data)
    def get_question(self, ex): return ex["prompt"]
    def get_answer(self, ex): return ex["canonical_solution"]
    def get_id(self, ex): return str(ex["task_id"])
    def get_context(self, ex): return None


class UnifiedDataLoader:
    def __init__(self, dataset_name: str):
        self.dataset_name = dataset_name.lower()
        self.loader = None
        self.dataset = None  # For fanoutqa/musique compatibility

        self.supported_datasets = [
            'fanoutqa', 'musique', 'mintaka', 'frames', 'crag', 
            'hotpotqa', 'gsm8k', 'aqua_rat', 'mbpp', 'humaneval'
        ]

        if self.dataset_name not in self.supported_datasets:
            raise ValueError(f"Unknown dataset: {self.dataset_name}. Supported: {self.supported_datasets}")

        # Instantiate the correct loader
        if self.dataset_name == "mintaka":
            self.loader = MintakaLoader()
        elif self.dataset_name == "frames":
            self.loader = FramesLoader()
        elif self.dataset_name == "crag":
            self.loader = CragLoader()
        elif self.dataset_name == "hotpotqa":
            self.loader = HotpotLoader()
        elif self.dataset_name == "gsm8k":
            self.loader = Gsm8kLoader()
        elif self.dataset_name == "aqua_rat":
            self.loader = AquaRatLoader()
        elif self.dataset_name == "mbpp":
            self.loader = MbppLoader()
        elif self.dataset_name == "humaneval":
            self.loader = HumanEvalLoader()
        # fanoutqa and musique are handled directly within this class for now
        elif self.dataset_name not in ['fanoutqa', 'musique']:
             # This should not be reached due to the check above, but as a safeguard:
            raise ValueError(f"No loader defined for dataset: {self.dataset_name}")

    def load_dataset(self, split: str = "dev") -> None:
        if self.loader:
            self.loader.load_dataset(split)
            self.dataset = self.loader.dataset
        elif self.dataset_name == "fanoutqa":
            if split.lower() in ["dev", "validation"]:
                self.dataset = fanoutqa.load_dev()
            elif split.lower() == "test":
                print("WARNING: FanoutQA test set does not include decompositions. Using dev set instead.")
                self.dataset = fanoutqa.load_dev()
            else:
                raise ValueError(f"Unsupported split '{split}' for FanoutQA.")
            print(f"Loaded {len(self.dataset)} examples from FanoutQA.")
        elif self.dataset_name == "musique":
            musique_data_dir = os.path.join(os.path.dirname(__file__), "..", "..", "musique", "data")
            # Following main.py, using the 'ans' version of the dataset.
            split_map = {"dev": "musique_ans_v1.0_dev.jsonl", "train": "musique_ans_v1.0_train.jsonl", "test": "musique_ans_v1.0_test.jsonl"}
            file_path = os.path.join(musique_data_dir, split_map.get(split.lower()))
            if not file_path or not os.path.exists(file_path):
                raise FileNotFoundError(f"MuSiQue data file not found: {file_path}")
            self.dataset = [json.loads(line) for line in open(file_path, 'r') if line.strip()]
            print(f"Loaded {len(self.dataset)} examples from MuSiQue.")

    def get_example(self, idx: int) -> Any:
        if self.dataset is None:
            raise ValueError("Dataset not loaded. Call load_dataset() first.")
        return self.dataset[idx]

    def get_question(self, example: Any) -> str:
        if self.loader:
            return self.loader.get_question(example)
        elif self.dataset_name == "fanoutqa":
            return example.question
        elif self.dataset_name == "musique":
            return example.get("question", "")
        return ""
    
    def get_final_question(self, example: Any) -> str:
        """Alias for get_question for compatibility."""
        return self.get_question(example)

    def get_answer(self, example: Any) -> Optional[str]:
        if self.loader:
            return self.loader.get_answer(example)
        elif self.dataset_name == "fanoutqa":
            return _convert_fanoutqa_answer_to_string(getattr(example, 'answer', None))
        elif self.dataset_name == "musique":
            ans = example.get("answer")
            return str(ans) if ans is not None else None
        return None
        
    def get_reference_answer(self, example: Any) -> Optional[str]:
        """Alias for get_answer for compatibility."""
        return self.get_answer(example)

    def get_id(self, example: Any) -> str:
        if self.loader:
            return self.loader.get_id(example)
        elif self.dataset_name == "fanoutqa":
            return example.id
        elif self.dataset_name == "musique":
            return example.get("id", "")
        return ""

    def get_context(self, example: Any) -> Optional[Any]:
        if self.loader:
            return self.loader.get_context(example)
        # FanoutQA and MuSiQue (ans format) don't have context in the primary object
        return None
        
    def get_context_paragraphs(self, example: Any) -> List[str]:
        """
        Get context paragraphs. Specific to MuSiQue-Full format.
        For other datasets, this can be adapted if they provide structured context.
        """
        if self.dataset_name == "musique":
            paragraphs = example.get("paragraphs", [])
            if paragraphs:
                return [[p.get("title", ""), p.get("paragraph_text", "")] for p in paragraphs]
        elif self.loader and hasattr(self.loader, 'get_context_paragraphs'):
             return self.loader.get_context_paragraphs(example)
        return []

    def get_subquestions_structured(self, example: Any) -> List[Dict[str, Any]]:
        sub_questions = []
        if self.dataset_name == "fanoutqa":
            if isinstance(example, DevQuestion) and example.decomposition:
                for sq_data in example.decomposition:
                    self._extract_fanoutqa_subquestions_recursive(sq_data, sub_questions)
        elif self.dataset_name == "musique":
            if "question_decomposition" in example and isinstance(example["question_decomposition"], list):
                for i, sq_data in enumerate(example["question_decomposition"]):
                    depends_on = [str(example["question_decomposition"][j]["id"]) for j in range(i)] if i > 0 else []
                    sub_questions.append({
                        "id": str(sq_data.get("id", f"musique_sq_{i}")),
                        "text": sq_data.get("question", ""),
                        "gold_answer": str(sq_data.get("answer")) if sq_data.get("answer") is not None else None,
                        "depends_on": depends_on
                    })
        return sub_questions

    def _extract_fanoutqa_subquestions_recursive(self, subquestion_data: DevSubquestion, all_sqs: List[Dict[str, Any]]):
        """Helper to recursively extract FanoutQA subquestions."""
        all_sqs.append({
            "id": subquestion_data.id,
            "text": subquestion_data.question,
            "gold_answer": _convert_fanoutqa_answer_to_string(subquestion_data.answer),
            "depends_on": list(subquestion_data.depends_on)
        })
        if subquestion_data.decomposition:
            for nested_sq in subquestion_data.decomposition:
                self._extract_fanoutqa_subquestions_recursive(nested_sq, all_sqs)

    def format_prediction_for_musique(self, example: Any, predicted_answer: str, predicted_support_idxs: List[int] = None, predicted_answerable: bool = True) -> Dict[str, Any]:
        if self.dataset_name != "musique":
            raise ValueError("This method is only for MuSiQue dataset")
        return {
            "id": example.get("id", ""),
            "predicted_answer": predicted_answer,
            "predicted_support_idxs": predicted_support_idxs or [],
            "predicted_answerable": predicted_answerable
        }

    def __len__(self) -> int:
        return len(self.dataset) if self.dataset is not None else 0