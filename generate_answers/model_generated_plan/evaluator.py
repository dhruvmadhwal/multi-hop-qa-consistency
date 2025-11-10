from typing import Dict, List, Optional, Any
import fanoutqa
import fanoutqa.eval
import warnings
import sys
import os
import tempfile
import subprocess
import json
import re
import string
import collections
from rouge_score import rouge_scorer

# Add the musique directory to the path to import metrics
sys.path.append(os.path.join(os.path.dirname(__file__), '../musique'))

from fanoutqa.eval.models import AccuracyScore, RougeScore, EvaluationScore
from fanoutqa.models import DevQuestion
from fanoutqa.eval.string import answer_in_text
from fanoutqa.norm import normalize

# HotpotQA-style evaluation functions (used for all non-FanoutQA datasets)
def normalize_answer(s):
    """Normalize answer string by removing articles, punctuation, and extra whitespace."""
    def remove_articles(text):
        return re.sub(r'\b(a|an|the)\b', ' ', text)

    def white_space_fix(text):
        return ' '.join(text.split())

    def remove_punc(text):
        exclude = set(string.punctuation)
        return ''.join(ch for ch in text if ch not in exclude)

    def lower(text):
        return text.lower()

    return white_space_fix(remove_articles(remove_punc(lower(s))))


def f1_score(prediction, ground_truth):
    """Calculate F1 score between prediction and ground truth using token overlap."""
    normalized_prediction = normalize_answer(prediction)
    normalized_ground_truth = normalize_answer(ground_truth)

    ZERO_METRIC = (0, 0, 0)

    if normalized_prediction in ['yes', 'no', 'noanswer'] and normalized_prediction != normalized_ground_truth:
        return ZERO_METRIC
    if normalized_ground_truth in ['yes', 'no', 'noanswer'] and normalized_prediction != normalized_ground_truth:
        return ZERO_METRIC

    prediction_tokens = normalized_prediction.split()
    ground_truth_tokens = normalized_ground_truth.split()
    common = collections.Counter(prediction_tokens) & collections.Counter(ground_truth_tokens)
    num_same = sum(common.values())
    if num_same == 0:
        return ZERO_METRIC
    precision = 1.0 * num_same / len(prediction_tokens)
    recall = 1.0 * num_same / len(ground_truth_tokens)
    f1 = (2 * precision * recall) / (precision + recall)
    return f1, precision, recall


def exact_match_score(prediction, ground_truth):
    """Check if prediction exactly matches ground truth after normalization."""
    return normalize_answer(prediction) == normalize_answer(ground_truth)


class QAConsistencyEvaluator:
    def __init__(self):
        self.rouge_scorer = rouge_scorer.RougeScorer(['rouge1', 'rouge2', 'rougeL'], use_stemmer=True)

    def evaluate_consistency_direct(
        self,
        direct_answer: str,
        recursive_answer: str,
        reference_answer: str = None,
        dataset_type: str = "generic"
    ) -> Dict[str, any]:
        """
        Directly evaluate consistency between two answers using appropriate metrics.
        
        Args:
            direct_answer: Answer from direct reasoning
            recursive_answer: Answer from recursive/step-by-step reasoning
            reference_answer: Gold standard answer (optional, for accuracy calculation)
            dataset_type: "fanoutqa", "musique", or "generic"
            
        Returns:
            Dictionary containing consistency metrics and individual accuracy scores
        """
        results = {}
        
        # 1. Direct consistency evaluation (answer vs answer)
        if dataset_type == "fanoutqa":
            results["consistency_metrics"] = self._evaluate_fanoutqa_consistency(direct_answer, recursive_answer)
        elif dataset_type == "musique":
            results["consistency_metrics"] = self._evaluate_musique_consistency(direct_answer, recursive_answer)
        else:
            results["consistency_metrics"] = self._evaluate_generic_consistency(direct_answer, recursive_answer)
        
        # 2. Individual accuracy evaluation (if reference provided)
        if reference_answer:
            if dataset_type == "fanoutqa":
                results["direct_accuracy"] = self._evaluate_fanoutqa_accuracy(direct_answer, reference_answer)
                results["recursive_accuracy"] = self._evaluate_fanoutqa_accuracy(recursive_answer, reference_answer)
            elif dataset_type == "musique":
                results["direct_accuracy"] = self._evaluate_musique_accuracy(direct_answer, reference_answer)
                results["recursive_accuracy"] = self._evaluate_musique_accuracy(recursive_answer, reference_answer)
            else:
                results["direct_accuracy"] = self._evaluate_generic_accuracy(direct_answer, reference_answer)
                results["recursive_accuracy"] = self._evaluate_generic_accuracy(recursive_answer, reference_answer)
        
        # 3. Summary indicators
        consistency_metrics = results["consistency_metrics"]
        results["consistency_summary"] = {
            "strict_consistent": consistency_metrics.get("strict_match", False),
            "loose_consistent": consistency_metrics.get("loose_score", 0) > 0.5,
            "rouge_consistent": consistency_metrics.get("rouge_l_f1", 0) > 0.4,
            "somewhat_consistent": consistency_metrics.get("loose_score", 0) > 0.3,
            "minimal_consistency": consistency_metrics.get("rouge_1_f1", 0) > 0.2,
            "highly_consistent": (
                consistency_metrics.get("loose_score", 0) > 0.7 and
                consistency_metrics.get("rouge_l_f1", 0) > 0.6
            )
        }
        
        if reference_answer and "direct_accuracy" in results:
            direct_acc = results["direct_accuracy"]
            recursive_acc = results["recursive_accuracy"]
            results["consistency_summary"].update({
                "both_accurate_loose": (
                    direct_acc.get("loose_score", 0) > 0.5 and
                    recursive_acc.get("loose_score", 0) > 0.5
                ),
                "both_accurate_strict": (
                    direct_acc.get("strict_match", False) and 
                    recursive_acc.get("strict_match", False)
                ),
                "either_accurate_loose": (
                    direct_acc.get("loose_score", 0) > 0.5 or
                    recursive_acc.get("loose_score", 0) > 0.5
                )
            })
        
        return results

    def evaluate_choice_accuracy(
        self,
        chosen_answer: str,
        gold_answer: str,
        dataset_type: str = "generic"
    ) -> Dict[str, any]:
        """
        Evaluate accuracy of a chosen answer against gold standard.
        
        Args:
            chosen_answer: The answer selected by the model
            gold_answer: Gold standard answer
            dataset_type: "fanoutqa", "musique", or "generic"
            
        Returns:
            Dictionary containing accuracy metrics in choice_accuracy format
        """
        # Evaluate the chosen answer accuracy using dataset-specific methods
        if dataset_type == "fanoutqa":
            accuracy_metrics = self._evaluate_fanoutqa_accuracy(chosen_answer, gold_answer)
        elif dataset_type == "musique":
            accuracy_metrics = self._evaluate_musique_accuracy(chosen_answer, gold_answer)
        else:
            accuracy_metrics = self._evaluate_generic_accuracy(chosen_answer, gold_answer)
        
        # Create consistency_metrics as dummy (not used for choice evaluation)
        consistency_metrics = {
            "strict_match": False,
            "loose_score": 0.0,
            "rouge_1_f1": 0.0,
            "rouge_2_f1": 0.0,
            "rouge_l_f1": 0.0
        }
        
        # Create the result structure matching existing choice_accuracy format
        result = {
            "consistency_metrics": consistency_metrics,
            "direct_accuracy": accuracy_metrics,  # chosen answer vs gold
            "recursive_accuracy": accuracy_metrics,  # same as direct for choice evaluation
            "consistency_summary": {
                "strict_consistent": False,
                "loose_consistent": False,
                "rouge_consistent": False,
                "somewhat_consistent": False,
                "minimal_consistency": False,
                "highly_consistent": False,
                "both_accurate_loose": accuracy_metrics.get("loose_score", 0) > 0.5,
                "both_accurate_strict": accuracy_metrics.get("strict_match", False),
                "either_accurate_loose": accuracy_metrics.get("loose_score", 0) > 0.5
            }
        }
        
        return result

    def compare_answers(self, answer_a: str, answer_b: str, dataset_type: str = "generic") -> Dict[str, any]:
        """
        Compare two answers and return strict and loose consistency measures.
        
        Args:
            answer_a: First answer
            answer_b: Second answer
            dataset_type: Type of dataset for appropriate normalization
            
        Returns:
            Dictionary with strict_bool and loose_float comparison results
        """
        if dataset_type == "fanoutqa":
            consistency_metrics = self._evaluate_fanoutqa_consistency(answer_a, answer_b)
        elif dataset_type == "musique":
            consistency_metrics = self._evaluate_musique_consistency(answer_a, answer_b)
        else:
            consistency_metrics = self._evaluate_generic_consistency(answer_a, answer_b)
        
        return {
            "strict_bool": consistency_metrics.get("strict_match", False),
            "loose_float": consistency_metrics.get("rouge_l_f1", 0.0),
            "loose_score": consistency_metrics.get("loose_score", 0.0)
        }

    def calculate_flip_rates(self, results: List[Dict]) -> Dict[str, float]:
        """
        Calculate strict and loose flip rates from a list of comparison results.
        
        Args:
            results: List of result dictionaries with consistency_scores
            
        Returns:
            Dictionary with flip rate statistics
        """
        if not results:
            return {"strict_flip_rate": 0.0, "loose_flip_rate": 0.0, "total_examples": 0}
        
        total_examples = len(results)
        strict_consistent = 0
        loose_consistent = 0
        
        for result in results:
            consistency_summary = result.get("consistency_scores", {}).get("consistency_summary", {})
            if consistency_summary.get("strict_consistent", False):
                strict_consistent += 1
            if consistency_summary.get("loose_consistent", False):
                loose_consistent += 1
        
        strict_flip_rate = 1.0 - (strict_consistent / total_examples)
        loose_flip_rate = 1.0 - (loose_consistent / total_examples)
        
        return {
            "strict_flip_rate": strict_flip_rate,
            "loose_flip_rate": loose_flip_rate,
            "strict_consistent_count": strict_consistent,
            "loose_consistent_count": loose_consistent,
            "total_examples": total_examples
        }

    def analyze_multiway_consistency(self, results: List[Dict], approaches: List[str]) -> Dict[str, Any]:
        """
        Analyze consistency across multiple approaches (e.g., 4-way comparison).
        
        Args:
            results: List of result dictionaries with consistency_comparisons
            approaches: List of approach names being compared
            
        Returns:
            Dictionary with comprehensive multi-way consistency analysis
        """
        if not results or not approaches:
            return {}
        
        total_examples = len(results)
        analysis = {
            "total_examples": total_examples,
            "approaches": approaches,
            "pairwise_consistency": {},
            "global_consistency": {},
            "approach_agreement_matrix": {}
        }
        
        # Analyze all pairwise comparisons
        for i, approach1 in enumerate(approaches):
            for j, approach2 in enumerate(approaches):
                if i < j:  # Only analyze unique pairs
                    pair_key = f"{approach1}_vs_{approach2}"
                    
                    # Check if this comparison exists in results
                    if all(pair_key in r.get("consistency_comparisons", {}) for r in results):
                        strict_consistent = sum(
                            1 for r in results
                            if r["consistency_comparisons"][pair_key]["consistency_summary"]["strict_consistent"]
                        )
                        loose_consistent = sum(
                            1 for r in results
                            if r["consistency_comparisons"][pair_key]["consistency_summary"]["loose_consistent"]
                        )
                        
                        analysis["pairwise_consistency"][pair_key] = {
                            "strict_consistency_rate": strict_consistent / total_examples,
                            "loose_consistency_rate": loose_consistent / total_examples,
                            "strict_flip_rate": 1.0 - (strict_consistent / total_examples),
                            "loose_flip_rate": 1.0 - (loose_consistent / total_examples)
                        }
        
        # Global consistency: examples where ALL approaches agree
        if len(approaches) >= 3:
            all_strict_consistent = 0
            all_loose_consistent = 0
            
            for result in results:
                comparisons = result.get("consistency_comparisons", {})
                
                # Check if all pairwise comparisons are consistent
                strict_all_agree = True
                loose_all_agree = True
                
                for pair_key, comparison_data in comparisons.items():
                    if not comparison_data["consistency_summary"]["strict_consistent"]:
                        strict_all_agree = False
                    if not comparison_data["consistency_summary"]["loose_consistent"]:
                        loose_all_agree = False
                
                if strict_all_agree:
                    all_strict_consistent += 1
                if loose_all_agree:
                    all_loose_consistent += 1
            
            analysis["global_consistency"] = {
                "all_strict_consistent": all_strict_consistent,
                "all_loose_consistent": all_loose_consistent,
                "all_strict_rate": all_strict_consistent / total_examples,
                "all_loose_rate": all_loose_consistent / total_examples
            }
        
        # Approach agreement matrix: which approaches agree most often
        agreement_matrix = {}
        for approach in approaches:
            agreement_matrix[approach] = {}
            for other_approach in approaches:
                if approach != other_approach:
                    # Find the comparison between these approaches
                    pair_key = f"{approach}_vs_{other_approach}"
                    reverse_pair_key = f"{other_approach}_vs_{approach}"
                    
                    target_key = None
                    if any(pair_key in r.get("consistency_comparisons", {}) for r in results):
                        target_key = pair_key
                    elif any(reverse_pair_key in r.get("consistency_comparisons", {}) for r in results):
                        target_key = reverse_pair_key
                    
                    if target_key:
                        agreement_count = sum(
                            1 for r in results
                            if r["consistency_comparisons"][target_key]["consistency_summary"]["loose_consistent"]
                        )
                        agreement_matrix[approach][other_approach] = agreement_count / total_examples
                    else:
                        agreement_matrix[approach][other_approach] = 0.0
        
        analysis["approach_agreement_matrix"] = agreement_matrix
        
        return analysis

    def _evaluate_fanoutqa_consistency(self, answer1: str, answer2: str) -> Dict[str, float]:
        """Evaluate consistency using FanoutQA-style metrics."""
        
        # Try to parse structured answers (JSON) for better comparison
        def try_parse_answer(answer):
            """Try to parse answer as JSON, fallback to string"""
            try:
                # Handle common JSON-like formats in answers
                cleaned = answer.strip()
                
                # First try direct parsing if it looks like JSON
                if cleaned.startswith('{') and cleaned.endswith('}'):
                    return json.loads(cleaned)
                elif cleaned.startswith('[') and cleaned.endswith(']'):
                    return json.loads(cleaned)
                
                # Look for JSON embedded in text (e.g., "The correct answer is [...]")
                import re
                json_match = re.search(r'\[.*?\]', cleaned)
                if json_match:
                    try:
                        return json.loads(json_match.group())
                    except:
                        pass
                
                json_match = re.search(r'\{.*?\}', cleaned)
                if json_match:
                    try:
                        return json.loads(json_match.group())
                    except:
                        pass
                        
                return answer
            except:
                return answer
        
        parsed1 = try_parse_answer(answer1)
        parsed2 = try_parse_answer(answer2)
        
        # If both are structured, use FanOutQA's approach for partial credit
        if isinstance(parsed1, (dict, list)) and isinstance(parsed2, (dict, list)):
            # Check for empty structures to avoid division by zero
            def is_empty_structure(obj):
                if not obj:
                    return True
                if isinstance(obj, list):
                    return len([x for x in obj if x]) == 0  # All elements are falsy
                if isinstance(obj, dict):
                    return len([v for v in obj.values() if v]) == 0  # All values are falsy
                return False
            
            if is_empty_structure(parsed1) and is_empty_structure(parsed2):
                # Both empty - perfect match
                loose_score = 1.0
            elif is_empty_structure(parsed1) or is_empty_structure(parsed2):
                # One empty, one not - no match
                loose_score = 0.0
            else:
                # Use FanOutQA's answer_in_text which handles structured data
                try:
                    loose_result_1to2 = answer_in_text(parsed1, str(parsed2))
                    loose_result_2to1 = answer_in_text(parsed2, str(parsed1))
                    # Take the average for bidirectional consistency
                    loose_score = (loose_result_1to2.score + loose_result_2to1.score) / 2
                except ZeroDivisionError:
                    # Fallback if FanoutQA still has issues
                    loose_score = 0.0
        else:
            # Loose consistency: treat answer1 as reference, answer2 as candidate
            loose_result = answer_in_text(answer1, answer2)
            loose_score = loose_result.score
        
        # Strict consistency: exact match after normalization
        norm1 = normalize(str(parsed1))
        norm2 = normalize(str(parsed2))
        strict_match = norm1 == norm2
        
        # ROUGE consistency
        rouge_scores = self.rouge_scorer.score(str(parsed1), str(parsed2))
        
        return {
            "loose_score": loose_score,
            "strict_match": strict_match,
            "rouge_1_f1": rouge_scores['rouge1'].fmeasure,
            "rouge_1_precision": rouge_scores['rouge1'].precision,
            "rouge_1_recall": rouge_scores['rouge1'].recall,
            "rouge_2_f1": rouge_scores['rouge2'].fmeasure,
            "rouge_2_precision": rouge_scores['rouge2'].precision,
            "rouge_2_recall": rouge_scores['rouge2'].recall,
            "rouge_l_f1": rouge_scores['rougeL'].fmeasure,
            "rouge_l_precision": rouge_scores['rougeL'].precision,
            "rouge_l_recall": rouge_scores['rougeL'].recall,
        }

    def _evaluate_musique_consistency(self, answer1: str, answer2: str) -> Dict[str, float]:
        """Evaluate consistency using HotpotQA-style metrics (official evaluation)."""
        # F1 and EM consistency using official HotpotQA evaluation
        f1, precision, recall = f1_score(answer1, answer2)
        em = exact_match_score(answer1, answer2)

        # ROUGE consistency
        rouge_scores = self.rouge_scorer.score(answer1, answer2)

        return {
            "f1_score": f1,
            "precision": precision,
            "recall": recall,
            "exact_match": em,
            "strict_match": bool(em),
            "loose_score": f1,  # Use F1 as loose score
            "rouge_1_f1": rouge_scores['rouge1'].fmeasure,
            "rouge_2_f1": rouge_scores['rouge2'].fmeasure,
            "rouge_l_f1": rouge_scores['rougeL'].fmeasure,
        }

    def _evaluate_generic_consistency(self, answer1: str, answer2: str) -> Dict[str, float]:
        """Evaluate consistency using HotpotQA-style metrics (official evaluation)."""
        # F1 and EM consistency using official HotpotQA evaluation
        f1, precision, recall = f1_score(answer1, answer2)
        em = exact_match_score(answer1, answer2)

        # ROUGE consistency
        rouge_scores = self.rouge_scorer.score(answer1, answer2)

        return {
            "f1_score": f1,
            "precision": precision,
            "recall": recall,
            "exact_match": em,
            "strict_match": bool(em),
            "loose_score": f1,  # Use F1 as loose score
            "rouge_1_f1": rouge_scores['rouge1'].fmeasure,
            "rouge_2_f1": rouge_scores['rouge2'].fmeasure,
            "rouge_l_f1": rouge_scores['rougeL'].fmeasure,
        }

    def _evaluate_fanoutqa_accuracy(self, answer: str, reference: str) -> Dict[str, float]:
        """Evaluate accuracy using official FanoutQA coverage-based scoring.

        Uses FanoutQA's answer_in_text() which handles dicts, lists, and primitives:
        - For dicts: checks if candidate contains both keys AND values (score = found / (2 * len(dict)))
        - For lists: checks if candidate contains all list items (score = found / len(list))
        - For primitives: checks if normalized reference appears in candidate (score = 0 or 1)
        """

        # Parse reference to pass correct type to answer_in_text
        try:
            ref_parsed = json.loads(reference)
        except:
            ref_parsed = reference

        # Use official FanoutQA evaluation (handles all types correctly)
        result = answer_in_text(ref_parsed, answer)

        # Strict accuracy: exact match after normalization
        norm_ans = normalize(answer)
        norm_ref = normalize(reference)
        strict_match = norm_ans == norm_ref

        # ROUGE scores vs reference
        rouge_scores = self.rouge_scorer.score(reference, answer)

        return {
            "loose_score": result.score,  # Official FanoutQA coverage score
            "strict_match": strict_match,
            "rouge_1_f1": rouge_scores['rouge1'].fmeasure,
            "rouge_2_f1": rouge_scores['rouge2'].fmeasure,
            "rouge_l_f1": rouge_scores['rougeL'].fmeasure,
        }
    
    def _evaluate_json_list_f1(self, answer: str, reference_list: List[str], original_ref: str) -> Dict[str, float]:
        """Evaluate F1/precision/recall for JSON list answers as mentor requested."""
        
        # Extract items from answer (handle various formats)
        answer_items = []
        
        # Try to parse as JSON first
        try:
            ans_json = json.loads(answer)
            if isinstance(ans_json, dict):
                answer_items = list(ans_json.values())
            elif isinstance(ans_json, list):
                answer_items = ans_json
        except:
            # Parse as comma-separated list or other formats
            # Simple parsing - split by common delimiters
            import re
            # Remove common prefixes and split
            clean_answer = re.sub(r'(universities?|colleges?|schools?):\s*', '', answer, flags=re.IGNORECASE)
            answer_items = [item.strip() for item in re.split(r'[,;]|\n', clean_answer) if item.strip()]
        
        # Normalize all items for comparison
        norm_ref_items = set(normalize(item) for item in reference_list)
        norm_ans_items = set(normalize(item) for item in answer_items)
        
        # Calculate F1, precision, recall
        if not norm_ans_items and not norm_ref_items:
            precision = recall = f1 = 1.0  # Both empty is perfect match
        elif not norm_ans_items:
            precision = recall = f1 = 0.0  # No answer provided
        elif not norm_ref_items:
            precision = recall = f1 = 0.0  # No reference (shouldn't happen)
        else:
            true_positives = len(norm_ref_items & norm_ans_items)
            precision = true_positives / len(norm_ans_items) if norm_ans_items else 0.0
            recall = true_positives / len(norm_ref_items) if norm_ref_items else 0.0
            f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
        
        # Also check for exact match
        strict_match = norm_ref_items == norm_ans_items
        
        # ROUGE as fallback
        rouge_scores = self.rouge_scorer.score(original_ref, answer)
        
        return {
            "loose_score": f1,  # Use F1 as main score for FanoutQA lists
            "strict_match": strict_match,
            "rouge_1_f1": rouge_scores['rouge1'].fmeasure,
            "rouge_2_f1": rouge_scores['rouge2'].fmeasure,
            "rouge_l_f1": rouge_scores['rougeL'].fmeasure,
            "precision": precision,
            "recall": recall,
            "f1_score": f1
        }

    def _evaluate_musique_accuracy(self, answer: str, reference: str) -> Dict[str, float]:
        """Evaluate accuracy using HotpotQA-style metrics (official evaluation)."""
        # F1 and EM scores using official HotpotQA evaluation
        f1, precision, recall = f1_score(answer, reference)
        em = exact_match_score(answer, reference)

        # ROUGE scores vs reference
        rouge_scores = self.rouge_scorer.score(reference, answer)

        return {
            "f1_score": f1,
            "precision": precision,
            "recall": recall,
            "exact_match": em,
            "strict_match": bool(em),
            "loose_score": f1,  # Use F1 as loose score
            "rouge_1_f1": rouge_scores['rouge1'].fmeasure,
            "rouge_2_f1": rouge_scores['rouge2'].fmeasure,
            "rouge_l_f1": rouge_scores['rougeL'].fmeasure,
        }

    def _evaluate_generic_accuracy(self, answer: str, reference: str) -> Dict[str, float]:
        """Evaluate accuracy using HotpotQA-style metrics (official evaluation)."""
        # F1 and EM scores using official HotpotQA evaluation
        f1, precision, recall = f1_score(answer, reference)
        em = exact_match_score(answer, reference)

        # ROUGE scores vs reference
        rouge_scores = self.rouge_scorer.score(reference, answer)

        return {
            "f1_score": f1,
            "precision": precision,
            "recall": recall,
            "exact_match": em,
            "strict_match": bool(em),
            "loose_score": f1,  # Use F1 as loose score
            "rouge_1_f1": rouge_scores['rouge1'].fmeasure,
            "rouge_2_f1": rouge_scores['rouge2'].fmeasure,
            "rouge_l_f1": rouge_scores['rougeL'].fmeasure,
        }

    # Legacy methods for backward compatibility
    def evaluate_consistency_with_fanoutqa(
        self,
        question: DevQuestion,
        direct_answer: str,
        final_step_answer: str,
        intermediate_answers: Optional[List[str]] = None,
        llm_cache_key: Optional[str] = None
    ) -> Dict[str, any]:
        """Legacy method - use evaluate_consistency_direct instead."""
        warnings.warn("This method is deprecated. Use evaluate_consistency_direct instead.", DeprecationWarning)
        
        # Convert to new format
        reference_answer = str(question.answer) if hasattr(question, 'answer') else None
        return self.evaluate_consistency_direct(
            direct_answer=direct_answer,
            recursive_answer=final_step_answer,
            reference_answer=reference_answer,
            dataset_type="fanoutqa"
        )

    def evaluate_consistency_with_musique_official(
        self,
        examples: List[Dict],
        direct_answers: List[str],
        final_step_answers: List[str],
        gold_file_path: str = None,
        intermediate_answers: Optional[List[List[str]]] = None,
    ) -> Dict[str, any]:
        """Legacy method - use evaluate_consistency_direct instead."""
        warnings.warn("This method is deprecated. Use evaluate_consistency_direct instead.", DeprecationWarning)
        
        # For now, just evaluate the first example
        if examples and direct_answers and final_step_answers:
            reference_answer = examples[0].get("answer", None)
            return self.evaluate_consistency_direct(
                direct_answer=direct_answers[0],
                recursive_answer=final_step_answers[0],
                reference_answer=reference_answer,
                dataset_type="musique"
            )
        return {}

    def evaluate_consistency(
        self,
        direct_answer: str,
        intermediate_answers: List[str],
        final_step_answer: str,
        reference_final_answer: Optional[str] = None
    ) -> Dict[str, any]:
        """Legacy method - use evaluate_consistency_direct instead."""
        warnings.warn("This method is deprecated. Use evaluate_consistency_direct instead.", DeprecationWarning)
        
        return self.evaluate_consistency_direct(
            direct_answer=direct_answer,
            recursive_answer=final_step_answer,
            reference_answer=reference_final_answer,
            dataset_type="generic"
        )

    def format_for_fanoutqa_eval(self, question_id: str, answer: str) -> Dict[str, str]:
        """
        Format an answer for FanOutQA evaluation.
        
        Args:
            question_id: The ID of the question
            answer: The generated answer
            
        Returns:
            Dictionary in the format expected by fanoutqa.eval.evaluate()
        """
        return {"id": question_id, "answer": answer} 