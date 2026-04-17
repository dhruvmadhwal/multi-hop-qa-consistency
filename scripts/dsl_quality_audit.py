#!/usr/bin/env python3
"""
DSL Quality Audit Script

Detects two additional quality issues not caught by existing validation:
1. Over-decomposition: Questions that should be single-hop but have multi-hop DSLs
2. Final-step mismatch: The DSL's last question doesn't answer the original question

Generates a human-reviewable report for filtering decisions.
"""

import json
import re
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
import csv


@dataclass
class AuditResult:
    id: str
    question: str
    answer: str
    dsl: str
    num_hops: int
    last_question: str
    issues: list = field(default_factory=list)

    # Heuristic scores
    question_complexity_score: float = 0.0  # Higher = more complex
    final_step_similarity: float = 0.0  # Higher = more similar

    @property
    def needs_review(self) -> bool:
        return len(self.issues) > 0


def extract_qa_calls(dsl: str) -> list[str]:
    """Extract all qa_model() call questions from DSL."""
    # Match qa_model("...") patterns
    pattern = r'qa_model\s*\(\s*["\']([^"\']+)["\']'
    matches = re.findall(pattern, dsl, re.DOTALL)
    return matches


def get_last_question(dsl: str) -> Optional[str]:
    """Get the last qa_model() question from DSL."""
    questions = extract_qa_calls(dsl)
    return questions[-1] if questions else None


def compute_question_complexity(question: str) -> float:
    """
    Heuristic to estimate question complexity.
    Higher score = more likely to be multi-hop.
    """
    score = 0.0
    q_lower = question.lower()

    # Multi-hop indicators (add points)
    multi_hop_patterns = [
        (r'\bwho\b.*\b(that|which|whose)\b', 1.5),  # "Who X that Y"
        (r'\bwhat\b.*\b(that|which)\b', 1.5),       # "What X that Y"
        (r'\bwhere\b.*\b(that|which)\b', 1.5),      # "Where X that Y"
        (r'\bof\s+(the|a)\s+\w+\s+(who|that|which)\b', 2.0),  # "of the X who/that"
        (r'based on', 1.0),                          # Bridging indicator
        (r'part of', 1.0),                           # Bridging indicator
        (r'member of', 1.0),                         # Bridging indicator
        (r'born in.*died in|died in.*born in', 2.0), # Comparison
        (r'more than|less than|greater than', 1.5),  # Comparison
        (r'\bor\b', 1.0),                            # Comparison questions
        (r'both\s+\w+\s+and\s+\w+', 1.5),            # Both X and Y
        (r'same\s+\w+\s+as', 1.5),                   # Same X as
        (r'before|after', 1.0),                      # Temporal relations
    ]

    for pattern, weight in multi_hop_patterns:
        if re.search(pattern, q_lower):
            score += weight

    # Single-hop indicators (subtract points)
    single_hop_patterns = [
        (r'^(what|who|where|when|which|how)\s+(is|was|are|were|did|does)\s+\w+\??$', -2.0),  # Simple factoid
        (r'^(is|are|was|were|did|does|do)\s+', -1.0),  # Yes/no questions
        (r'^\w+\s+\w+\s+\w+\??$', -1.5),  # Very short questions (3 words)
    ]

    for pattern, weight in single_hop_patterns:
        if re.search(pattern, q_lower):
            score += weight

    # Length-based adjustment
    word_count = len(question.split())
    if word_count < 8:
        score -= 0.5
    elif word_count > 20:
        score += 0.5

    return score


def compute_similarity(original: str, last_q: str) -> float:
    """
    Compute simple similarity between original question and last DSL question.
    Higher = more similar (good for assistive mode).
    """
    if not last_q:
        return 0.0

    # Normalize
    orig_words = set(re.findall(r'\w+', original.lower()))
    last_words = set(re.findall(r'\w+', last_q.lower()))

    # Remove common stopwords
    stopwords = {'the', 'a', 'an', 'is', 'are', 'was', 'were', 'of', 'in', 'to', 'what', 'who', 'where', 'when', 'which', 'how'}
    orig_words -= stopwords
    last_words -= stopwords

    if not orig_words or not last_words:
        return 0.0

    # Jaccard similarity
    intersection = len(orig_words & last_words)
    union = len(orig_words | last_words)

    return intersection / union if union > 0 else 0.0


def detect_over_decomposition(question: str, num_hops: int, complexity_score: float) -> bool:
    """
    Detect if a question is over-decomposed.
    Returns True if question seems simple but has multi-hop DSL.
    """
    if num_hops <= 1:
        return False  # Not over-decomposed

    # If complexity score is low but hops are high, it's likely over-decomposed
    if complexity_score < 0 and num_hops >= 2:
        return True

    # Very simple questions with 2+ hops
    if complexity_score < 0.5 and num_hops >= 3:
        return True

    return False


def detect_final_step_mismatch(original: str, last_question: str, answer: str, similarity: float) -> bool:
    """
    Detect if the final DSL step doesn't actually answer the original question.
    """
    if not last_question:
        return True  # No final question is definitely a mismatch

    # Very low similarity suggests mismatch
    if similarity < 0.1:
        return True

    # Check if the last question asks for something different than original
    orig_lower = original.lower()
    last_lower = last_question.lower()

    # Check question type mismatch
    orig_type = None
    if orig_lower.startswith(('who', 'whom')):
        orig_type = 'person'
    elif orig_lower.startswith('where'):
        orig_type = 'place'
    elif orig_lower.startswith('when'):
        orig_type = 'time'
    elif orig_lower.startswith(('is ', 'are ', 'was ', 'were ', 'did ', 'does ', 'do ')):
        orig_type = 'yesno'
    elif orig_lower.startswith('how many') or orig_lower.startswith('how much'):
        orig_type = 'quantity'

    last_type = None
    if last_lower.startswith(('who', 'whom')):
        last_type = 'person'
    elif last_lower.startswith('where'):
        last_type = 'place'
    elif last_lower.startswith('when'):
        last_type = 'time'
    elif last_lower.startswith(('is ', 'are ', 'was ', 'were ', 'did ', 'does ', 'do ')):
        last_type = 'yesno'
    elif last_lower.startswith('how many') or last_lower.startswith('how much'):
        last_type = 'quantity'

    # Type mismatch is a strong signal
    if orig_type and last_type and orig_type != last_type:
        # Exception: intermediate to final is okay in some cases
        if similarity > 0.3:  # But still has some overlap
            return False
        return True

    return False


def audit_dsl(item: dict) -> AuditResult:
    """Audit a single DSL item."""
    question = item.get('question', '')
    answer = item.get('answer', '')
    dsl = item.get('dsl', '')
    item_id = item.get('id', '')

    questions = extract_qa_calls(dsl)
    num_hops = len(questions)
    last_question = questions[-1] if questions else ''

    complexity_score = compute_question_complexity(question)
    similarity = compute_similarity(question, last_question)

    issues = []

    # Check for over-decomposition
    if detect_over_decomposition(question, num_hops, complexity_score):
        issues.append('over_decomposition')

    # Check for final-step mismatch
    if detect_final_step_mismatch(question, last_question, answer, similarity):
        issues.append('final_step_mismatch')

    return AuditResult(
        id=item_id,
        question=question,
        answer=answer,
        dsl=dsl,
        num_hops=num_hops,
        last_question=last_question,
        issues=issues,
        question_complexity_score=complexity_score,
        final_step_similarity=similarity
    )


def audit_dataset(dsl_path: Path) -> list[AuditResult]:
    """Audit all DSLs in a dataset file."""
    with open(dsl_path, 'r') as f:
        data = json.load(f)

    return [audit_dsl(item) for item in data]


def generate_report(results: dict[str, list[AuditResult]], output_dir: Path):
    """Generate human-reviewable report."""
    output_dir.mkdir(parents=True, exist_ok=True)

    # Summary statistics
    summary = {}
    for dataset, audits in results.items():
        total = len(audits)
        over_decomp = sum(1 for a in audits if 'over_decomposition' in a.issues)
        final_mismatch = sum(1 for a in audits if 'final_step_mismatch' in a.issues)
        any_issue = sum(1 for a in audits if a.needs_review)

        summary[dataset] = {
            'total': total,
            'over_decomposition': over_decomp,
            'final_step_mismatch': final_mismatch,
            'any_new_issue': any_issue,
            'over_decomposition_pct': round(100 * over_decomp / total, 1) if total > 0 else 0,
            'final_step_mismatch_pct': round(100 * final_mismatch / total, 1) if total > 0 else 0,
        }

    # Write summary JSON
    with open(output_dir / 'audit_summary.json', 'w') as f:
        json.dump(summary, f, indent=2)

    # Write detailed CSV for human review
    for dataset, audits in results.items():
        flagged = [a for a in audits if a.needs_review]
        if not flagged:
            continue

        csv_path = output_dir / f'{dataset}_flagged_for_review.csv'
        with open(csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                'id', 'issues', 'question', 'answer', 'num_hops',
                'last_question', 'complexity_score', 'similarity', 'dsl'
            ])
            for a in flagged:
                writer.writerow([
                    a.id,
                    '|'.join(a.issues),
                    a.question,
                    a.answer,
                    a.num_hops,
                    a.last_question,
                    round(a.question_complexity_score, 2),
                    round(a.final_step_similarity, 2),
                    a.dsl.replace('\n', ' | ')
                ])

    # Write all IDs flagged for easy filtering
    all_flagged = {}
    for dataset, audits in results.items():
        all_flagged[dataset] = {
            'over_decomposition': [a.id for a in audits if 'over_decomposition' in a.issues],
            'final_step_mismatch': [a.id for a in audits if 'final_step_mismatch' in a.issues],
        }

    with open(output_dir / 'flagged_ids.json', 'w') as f:
        json.dump(all_flagged, f, indent=2)

    return summary


def print_summary(summary: dict):
    """Print summary to console."""
    print("\n" + "=" * 80)
    print("DSL QUALITY AUDIT SUMMARY")
    print("=" * 80)
    print(f"\n{'Dataset':<15} {'Total':>8} {'OverDecomp':>12} {'FinalMismatch':>15} {'Any Issue':>12}")
    print("-" * 70)

    for dataset, stats in summary.items():
        print(f"{dataset:<15} {stats['total']:>8} "
              f"{stats['over_decomposition']:>8} ({stats['over_decomposition_pct']:>4.1f}%) "
              f"{stats['final_step_mismatch']:>10} ({stats['final_step_mismatch_pct']:>4.1f}%) "
              f"{stats['any_new_issue']:>8}")

    print("-" * 70)
    print("\nNote: These are ADDITIONAL issues beyond existing validation (one_hop, no_compose, etc.)")
    print("Review the CSV files for human judgment on borderline cases.")


def main():
    root = Path('/home/antonxue/david/multi-hop-qa-consistency')
    processed_dir = root / 'data' / 'processed'
    output_dir = root / 'analysis' / 'dsl_audit'

    datasets = ['hotpotqa', 'crag', 'mintaka', 'bamboogle', 'musique', 'frames']

    results = {}
    for dataset in datasets:
        dsl_path = processed_dir / dataset / f'{dataset}_dsl.json'
        if dsl_path.exists():
            print(f"Auditing {dataset}...")
            results[dataset] = audit_dataset(dsl_path)
        else:
            print(f"Warning: {dsl_path} not found, skipping")

    print("\nGenerating report...")
    summary = generate_report(results, output_dir)
    print_summary(summary)

    print(f"\nDetailed reports written to: {output_dir}")


if __name__ == '__main__':
    main()
