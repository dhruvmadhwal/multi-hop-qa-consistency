#!/usr/bin/env python3
"""
Scan DSL files for failure modes:
1. No-compose: >=2 qa_model(...) calls but no dependency/compose step (no later reference to earlier answers)
2. Yes/no misframed: gold answer is yes/no, but the last DSL subquestion is WH-* (what/who/when/where/which/how)
3. Truncated DSL: qa_model( appears but the quoted string is cut off / unparseable
4. One-hop: Only 1 qa_model(...) call (not truly multi-hop)
5. Scope mismatch: Question mentions specific date but DSL asks broader range (narrow heuristic)

Outputs a report and optionally a JSON file with IDs to remove.
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

# WH-question starters (case-insensitive)
WH_PATTERNS = [
    r"^what\b",
    r"^who\b",
    r"^when\b",
    r"^where\b",
    r"^which\b",
    r"^how\b",
    r"^why\b",
]

# Yes/No answer patterns
YES_NO_PATTERNS = [
    r"^yes\b",
    r"^no\b",
    r"^true\b",
    r"^false\b",
]


def load_dsl_file(path: Path) -> List[Dict[str, Any]]:
    """Load a DSL JSON file."""
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def count_qa_model_calls(dsl: str) -> int:
    """Count the number of qa_model(...) calls in a DSL string."""
    return len(re.findall(r"qa_model\s*\(", dsl))


def extract_qa_model_questions(dsl: str) -> List[str]:
    """Extract the question strings from qa_model calls."""
    # Match qa_model("..." or qa_model('...'
    questions = []
    # Pattern to match qa_model calls and capture the first argument
    # Handles both single and double quotes
    pattern = r'qa_model\s*\(\s*["\']([^"\']*)["\']'
    matches = re.findall(pattern, dsl)
    return matches


def get_last_qa_question(dsl: str) -> str | None:
    """Get the last qa_model question string."""
    questions = extract_qa_model_questions(dsl)
    if questions:
        return questions[-1]
    return None


def is_wh_question(question: str) -> bool:
    """Check if a question starts with a WH-word."""
    if not question:
        return False
    question_lower = question.strip().lower()
    for pattern in WH_PATTERNS:
        if re.match(pattern, question_lower):
            return True
    return False


def is_yes_no_answer(answer: str) -> bool:
    """Check if the gold answer is yes/no type."""
    if not answer:
        return False
    answer_lower = str(answer).strip().lower()
    for pattern in YES_NO_PATTERNS:
        if re.match(pattern, answer_lower):
            return True
    return False


def has_dependency(dsl: str) -> bool:
    """
    Check if any qa_model call references a previous answer variable.
    E.g., {answer_1} in the question or answer_1=answer_1 in kwargs.
    """
    lines = dsl.split("\n")
    defined_vars: Set[str] = set()

    for line in lines:
        # Check for variable definitions: answer_N: str = qa_model(...)
        def_match = re.match(r"(answer_\d+)\s*:\s*str\s*=", line)
        if def_match:
            var_name = def_match.group(1)

            # Check if this line references any previously defined variable
            for prev_var in defined_vars:
                # Check for {prev_var} in the question string
                if f"{{{prev_var}}}" in line:
                    return True
                # Check for prev_var=prev_var in kwargs
                if f"{prev_var}={prev_var}" in line:
                    return True
                # Check for prev_var= (reference in kwargs)
                if re.search(rf"\b{prev_var}\s*=", line):
                    return True

            defined_vars.add(var_name)

    return False


def is_truncated_dsl(dsl: str) -> bool:
    """
    Check if the DSL is truncated (qa_model call with incomplete quoted string).
    """
    if not dsl or not dsl.strip():
        return False

    # Check for common truncation patterns
    # 1. Unbalanced quotes
    dsl_stripped = dsl.strip()

    # Count quotes (simple heuristic)
    double_quotes = dsl_stripped.count('"')
    single_quotes = dsl_stripped.count("'")

    # 2. qa_model call that doesn't close properly
    # Find all qa_model calls
    qa_calls = re.findall(r'qa_model\s*\([^)]*$', dsl_stripped, re.MULTILINE)
    if qa_calls:
        return True

    # 3. Line that ends mid-string
    lines = dsl_stripped.split("\n")
    for line in lines:
        # Check if line has qa_model( but string is not closed
        if "qa_model(" in line:
            # Count parentheses after qa_model
            paren_count = 0
            in_string = False
            string_char = None
            escape_next = False

            idx = line.find("qa_model(")
            if idx >= 0:
                for char in line[idx:]:
                    if escape_next:
                        escape_next = False
                        continue
                    if char == '\\':
                        escape_next = True
                        continue
                    if not in_string:
                        if char in ('"', "'"):
                            in_string = True
                            string_char = char
                        elif char == '(':
                            paren_count += 1
                        elif char == ')':
                            paren_count -= 1
                    else:
                        if char == string_char:
                            in_string = False
                            string_char = None

                # If we're still in a string or parens aren't balanced, it's truncated
                if in_string or paren_count > 0:
                    return True

    # 4. Last line ends with open quote or incomplete expression
    last_line = lines[-1].strip() if lines else ""
    if last_line and (
        last_line.endswith('"') and last_line.count('"') % 2 != 0 or
        last_line.endswith("'") and last_line.count("'") % 2 != 0 or
        last_line.endswith(",") or
        last_line.endswith("(") or
        last_line.endswith("=")
    ):
        return True

    return False


def has_scope_mismatch(question: str, dsl: str) -> bool:
    """
    Check for scope mismatch: question mentions specific date but DSL asks broader range.
    This is a narrow heuristic - checks for month/year specifics vs season/year range patterns.
    """
    if not question or not dsl:
        return False

    question_lower = question.lower()
    dsl_lower = dsl.lower()

    # Look for specific month-year patterns in question
    month_year_pattern = r"(january|february|march|april|may|june|july|august|september|october|november|december)\s+20\d{2}"
    date_pattern = r"20\d{2}-\d{2}"  # e.g., 2022-12

    question_has_specific = bool(re.search(month_year_pattern, question_lower)) or bool(re.search(date_pattern, question_lower))

    if question_has_specific:
        # Check if DSL has broader patterns
        broader_patterns = [
            r"season",
            r"20\d{2}-20\d{2}",  # year range like 2022-2023
            r"fiscal year",
            r"quarter",
        ]
        for pattern in broader_patterns:
            if re.search(pattern, dsl_lower):
                return True

    return False


def scan_dsl_file(
    path: Path, dataset_name: str
) -> Tuple[Dict[str, List[str]], Dict[str, int]]:
    """
    Scan a DSL file for all failure modes.

    Returns:
        - Dict mapping failure mode name to list of IDs
        - Dict mapping failure mode name to count
    """
    data = load_dsl_file(path)

    failures: Dict[str, List[str]] = {
        "no_compose": [],
        "yes_no_misframed": [],
        "truncated_dsl": [],
        "one_hop": [],
        "scope_mismatch": [],
    }

    for item in data:
        item_id = str(item.get("id", ""))
        question = item.get("question", "")
        answer = str(item.get("answer", ""))
        dsl = item.get("dsl", "")

        if not dsl:
            continue

        num_calls = count_qa_model_calls(dsl)

        # Check for one-hop
        if num_calls == 1:
            failures["one_hop"].append(item_id)

        # Check for no-compose (>=2 calls but no dependency)
        if num_calls >= 2 and not has_dependency(dsl):
            failures["no_compose"].append(item_id)

        # Check for yes/no misframed
        if is_yes_no_answer(answer):
            last_q = get_last_qa_question(dsl)
            if last_q and is_wh_question(last_q):
                failures["yes_no_misframed"].append(item_id)

        # Check for truncated DSL
        if is_truncated_dsl(dsl):
            failures["truncated_dsl"].append(item_id)

        # Check for scope mismatch
        if has_scope_mismatch(question, dsl):
            failures["scope_mismatch"].append(item_id)

    counts = {k: len(v) for k, v in failures.items()}

    return failures, counts


def print_report(
    dataset_name: str,
    total: int,
    failures: Dict[str, List[str]],
    counts: Dict[str, int],
    verbose: bool = False,
) -> None:
    """Print a formatted report of failure modes."""
    print(f"\n{'='*60}")
    print(f"Dataset: {dataset_name} (N={total})")
    print(f"{'='*60}")

    for failure_type, ids in failures.items():
        count = counts[failure_type]
        print(f"  {failure_type:20s}: {count:4d} ({100*count/total:.1f}%)")
        if verbose and ids:
            print(f"    IDs: {', '.join(ids[:10])}{'...' if len(ids) > 10 else ''}")

    # Total unique failures
    all_failed_ids = set()
    for ids in failures.values():
        all_failed_ids.update(ids)
    print(f"  {'TOTAL UNIQUE':20s}: {len(all_failed_ids):4d} ({100*len(all_failed_ids)/total:.1f}%)")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Scan DSL files for failure modes."
    )
    parser.add_argument(
        "--datasets",
        type=str,
        nargs="+",
        default=["crag", "hotpotqa", "mintaka", "bamboogle", "musique", "frames"],
        help="Datasets to scan.",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=REPO_ROOT / "data" / "processed",
        help="Base directory for processed data.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output JSON file for failure IDs (optional).",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print sample IDs for each failure mode.",
    )
    args = parser.parse_args()

    all_results: Dict[str, Dict[str, Any]] = {}

    print("DSL Failure Mode Scanner")
    print("=" * 60)

    for dataset in args.datasets:
        dsl_path = args.data_dir / dataset / f"{dataset}_dsl.json"
        if not dsl_path.exists():
            print(f"Skipping {dataset}: {dsl_path} not found")
            continue

        data = load_dsl_file(dsl_path)
        failures, counts = scan_dsl_file(dsl_path, dataset)

        print_report(dataset, len(data), failures, counts, args.verbose)

        all_results[dataset] = {
            "total": len(data),
            "failures": failures,
            "counts": counts,
        }

    # Summary table
    print("\n" + "=" * 80)
    print("SUMMARY TABLE")
    print("=" * 80)
    header = f"{'dataset':12s} {'N':>5s} {'no-compose':>12s} {'yes/no gold':>12s} {'WH-misframe':>12s} {'truncated':>10s} {'one-hop':>8s}"
    print(header)
    print("-" * 80)

    for dataset, result in all_results.items():
        counts = result["counts"]
        total = result["total"]

        # Count yes/no gold answers
        dsl_path = args.data_dir / dataset / f"{dataset}_dsl.json"
        data = load_dsl_file(dsl_path)
        yes_no_count = sum(1 for item in data if is_yes_no_answer(str(item.get("answer", ""))))

        print(
            f"{dataset:12s} {total:>5d} {counts['no_compose']:>12d} {yes_no_count:>12d} "
            f"{counts['yes_no_misframed']:>12d} {counts['truncated_dsl']:>10d} {counts['one_hop']:>8d}"
        )

    # Output to JSON if requested
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", encoding="utf-8") as f:
            json.dump(all_results, f, indent=2)
        print(f"\nResults written to {args.output}")


if __name__ == "__main__":
    main()
