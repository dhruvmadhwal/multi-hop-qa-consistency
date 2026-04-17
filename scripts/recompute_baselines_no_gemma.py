#!/usr/bin/env python3
"""Recompute baseline statistics excluding gemma-3-4B."""

import pandas as pd
import numpy as np
import json

# Read data
df = pd.read_csv('/home/antonxue/david/multi-hop-qa-consistency/baselines_all.tsv', sep='\t')

# Exclude gemma
df = df[~df['model'].str.contains('gemma', case=False)]

print(f"Models remaining: {df['model'].unique()}")
print(f"Total rows after filtering: {len(df)}")

# Standardize baseline names
baseline_map = {
    'ays': 'AYS',
    'idk': 'IDK',
    'ic_idk': 'IC-IDK',
    'IC-IDK': 'IC-IDK',
    'pairwise_assistive': 'Disagree(A)',
    'pairwise_incremental': 'Disagree(S)',
    'pairwise_model_generated': 'Disagree(MGP)',
    'self_consistency': 'Self-Consistency'
}
df['baseline_std'] = df['baseline'].map(baseline_map)

# Define model performance levels (without gemma)
# LOW: <30% base accuracy
# MID: 30-50% base accuracy
# HIGH: >50% base accuracy
model_levels = {
    'qwen-qwen3-8b': 'LOW',           # ~17%
    'meta-llama-llama-3-1-8b-instruct': 'LOW',  # ~21%
    'mistralai-mistral-7b-instruct-v0-3': 'LOW',  # ~22%
    'qwen-qwen3-32b': 'LOW',          # ~24%
    'qwen-qwen2-5-72b-instruct': 'MID',  # ~32%
    'meta-llama-llama-3-3-70b-instruct': 'MID',  # ~40%
    'google-gemini-2-5-flash': 'HIGH',  # ~65%
    'google-gemini-2-5-pro': 'HIGH',    # ~70%
    'gemini-2.5-pro': 'HIGH',           # same as above
    'gpt-5-1': 'HIGH',                  # ~73%
    'gpt-5.1': 'HIGH',                  # same as above
}

df['level'] = df['model'].map(model_levels)

# Compute balanced accuracy and TNR for each row
df['TPR'] = df['Recall']  # TPR = TP / (TP + FN) = Recall
df['TNR'] = df['TN'] / (df['TN'] + df['FP'])  # True Negative Rate
df['Balanced_Acc'] = (df['TPR'] + df['TNR']) / 2

# === PER-DATASET SUMMARY (for baseline_prf.tex) ===
print("\n" + "="*80)
print("PER-DATASET SUMMARY (for baseline_prf.tex)")
print("="*80)

datasets = ['bamboogle', 'crag', 'frames', 'hotpotqa', 'mintaka', 'musique']
baselines_main = ['AYS', 'IDK', 'IC-IDK', 'Disagree(A)', 'Disagree(S)']

results_prf = {}
for dataset in datasets:
    results_prf[dataset] = {}
    for baseline in baselines_main:
        subset = df[(df['dataset'] == dataset) & (df['baseline_std'] == baseline)]
        if len(subset) > 0:
            results_prf[dataset][baseline] = {
                'P': subset['Precision'].mean() * 100,
                'R': subset['Recall'].mean() * 100,
                'F1': subset['F1'].mean() * 100,
                'Cov': subset['Coverage'].mean() * 100,
                'A@C': subset['Acc@Cov'].mean() * 100,
            }

# Print per-dataset results
for dataset in datasets:
    print(f"\n{dataset.upper()}")
    print("-" * 60)
    for baseline in baselines_main:
        if baseline in results_prf[dataset]:
            r = results_prf[dataset][baseline]
            print(f"  {baseline:15s}: P={r['P']:.1f}, R={r['R']:.1f}, F1={r['F1']:.1f}, Cov={r['Cov']:.1f}, A@C={r['A@C']:.1f}")
        else:
            print(f"  {baseline:15s}: --")

# === OVERALL AGGREGATES ===
print("\n" + "="*80)
print("OVERALL AGGREGATES (AYS vs Disagree(A))")
print("="*80)

for baseline in ['AYS', 'Disagree(A)', 'Disagree(S)']:
    subset = df[df['baseline_std'] == baseline]
    print(f"\n{baseline}:")
    print(f"  Balanced Acc: {subset['Balanced_Acc'].mean() * 100:.1f}%")
    print(f"  Decision Acc: {subset['Decision_Acc'].mean() * 100:.1f}%")
    print(f"  Coverage: {subset['Coverage'].mean() * 100:.1f}%")
    print(f"  Acc@Cov: {subset['Acc@Cov'].mean() * 100:.1f}%")

# === WIN RATE ANALYSIS ===
print("\n" + "="*80)
print("WIN RATE ANALYSIS (Disagree(A) vs baselines on Balanced Accuracy)")
print("="*80)

disagree_a = df[df['baseline_std'] == 'Disagree(A)'].set_index(['dataset', 'model'])['Balanced_Acc']

for baseline in ['AYS', 'IDK', 'IC-IDK']:
    other = df[df['baseline_std'] == baseline].set_index(['dataset', 'model'])['Balanced_Acc']
    common = disagree_a.index.intersection(other.index)
    if len(common) > 0:
        wins = sum(disagree_a.loc[common] > other.loc[common])
        total = len(common)
        print(f"vs {baseline}: {wins}/{total} = {wins/total*100:.0f}%")
        print(f"  Disagree(A) avg: {disagree_a.loc[common].mean()*100:.1f}%")
        print(f"  {baseline} avg: {other.loc[common].mean()*100:.1f}%")

# === PER-MODEL BREAKDOWN ===
print("\n" + "="*80)
print("PER-MODEL BREAKDOWN (for appendix table)")
print("="*80)

# Compute base accuracy per model (Direct accuracy)
# We'll compute from the Overall_Acc for AYS as a proxy for direct accuracy
base_acc = {}
for model in df['model'].unique():
    ays_rows = df[(df['model'] == model) & (df['baseline_std'] == 'AYS')]
    if len(ays_rows) > 0:
        # Use overall accuracy as proxy - but this includes abstentions
        # Better to compute from TP+TN / total
        total = ays_rows['TP'] + ays_rows['FP'] + ays_rows['TN'] + ays_rows['FN']
        correct = ays_rows['TP'] + ays_rows['TN']
        # Direct accuracy is harder to compute - let's use Overall_Acc
        base_acc[model] = ays_rows['Overall_Acc'].mean()

# Sort models by base accuracy
models_sorted = sorted(base_acc.keys(), key=lambda x: base_acc[x])

print(f"\n{'Model':<40} {'Level':<6} {'Base':>5} | {'AYS':>15} | {'Disagree(A)':>15}")
print(f"{'':<40} {'':<6} {'':>5} | {'Bal':>5} {'Dec':>4} {'Cov':>4} | {'Bal':>5} {'Dec':>4} {'Cov':>4}")
print("-" * 100)

per_model_results = []
for model in models_sorted:
    level = model_levels.get(model, 'UNK')
    base = base_acc[model] * 100

    ays = df[(df['model'] == model) & (df['baseline_std'] == 'AYS')]
    da = df[(df['model'] == model) & (df['baseline_std'] == 'Disagree(A)')]

    if len(ays) > 0 and len(da) > 0:
        ays_bal = ays['Balanced_Acc'].mean() * 100
        ays_dec = ays['Decision_Acc'].mean() * 100
        ays_cov = ays['Coverage'].mean() * 100
        ays_ac = ays['Acc@Cov'].mean() * 100

        da_bal = da['Balanced_Acc'].mean() * 100
        da_dec = da['Decision_Acc'].mean() * 100
        da_cov = da['Coverage'].mean() * 100
        da_ac = da['Acc@Cov'].mean() * 100

        print(f"{model:<40} {level:<6} {base:>4.0f}% | {ays_bal:>5.1f} {ays_dec:>4.0f} {ays_cov:>4.0f} | {da_bal:>5.1f} {da_dec:>4.0f} {da_cov:>4.0f}")

        per_model_results.append({
            'model': model,
            'level': level,
            'base': base,
            'ays_bal': ays_bal,
            'ays_dec': ays_dec,
            'ays_cov': ays_cov,
            'ays_ac': ays_ac,
            'da_bal': da_bal,
            'da_dec': da_dec,
            'da_cov': da_cov,
            'da_ac': da_ac,
        })

# === STRATIFIED BY PERFORMANCE LEVEL ===
print("\n" + "="*80)
print("STRATIFIED BY PERFORMANCE LEVEL (for baseline_stratified.tex)")
print("="*80)

for level in ['LOW', 'MID', 'HIGH']:
    level_df = df[df['level'] == level]
    n_models = level_df['model'].nunique()

    ays = level_df[level_df['baseline_std'] == 'AYS']
    da = level_df[level_df['baseline_std'] == 'Disagree(A)']

    if len(ays) > 0 and len(da) > 0:
        ays_base = ays['Overall_Acc'].mean() * 100
        ays_bal = ays['Balanced_Acc'].mean() * 100
        ays_dec = ays['Decision_Acc'].mean() * 100

        da_bal = da['Balanced_Acc'].mean() * 100
        da_dec = da['Decision_Acc'].mean() * 100

        delta = da_bal - ays_bal

        print(f"{level}: {n_models} models, Base={ays_base:.0f}%")
        print(f"  AYS: Bal={ays_bal:.1f}%, Dec={ays_dec:.0f}%")
        print(f"  Disagree(A): Bal={da_bal:.1f}%, Dec={da_dec:.0f}%")
        print(f"  Delta Bal: +{delta:.1f}pp")

# === SAVE RESULTS FOR FIGURE GENERATION ===
print("\n" + "="*80)
print("SAVING RESULTS FOR FIGURE GENERATION")
print("="*80)

# Per-dataset balanced accuracy for figure
figure_data = {
    'by_dataset': {},
    'by_level': {}
}

for dataset in datasets:
    figure_data['by_dataset'][dataset] = {}
    for baseline in ['AYS', 'Disagree(A)', 'Disagree(S)']:
        subset = df[(df['dataset'] == dataset) & (df['baseline_std'] == baseline)]
        if len(subset) > 0:
            figure_data['by_dataset'][dataset][baseline] = subset['Balanced_Acc'].mean() * 100

for level in ['LOW', 'MID', 'HIGH']:
    figure_data['by_level'][level] = {}
    for baseline in ['AYS', 'Disagree(A)', 'Disagree(S)']:
        subset = df[(df['level'] == level) & (df['baseline_std'] == baseline)]
        if len(subset) > 0:
            figure_data['by_level'][level][baseline] = subset['Balanced_Acc'].mean() * 100

# Save to JSON
with open('/home/antonxue/david/multi-hop-qa-consistency/analysis/derived/baseline_summary_no_gemma.json', 'w') as f:
    json.dump({
        'figure_data': figure_data,
        'per_model': per_model_results,
        'prf': results_prf,
    }, f, indent=2)

print("Saved to analysis/derived/baseline_summary_no_gemma.json")

# Print LaTeX-ready per-dataset table
print("\n" + "="*80)
print("LATEX TABLE DATA (baseline_prf.tex)")
print("="*80)

for baseline in baselines_main:
    row_parts = []
    for dataset in datasets:
        if baseline in results_prf.get(dataset, {}):
            r = results_prf[dataset][baseline]
            row_parts.append(f"${r['P']:.1f}$ & ${r['R']:.1f}$ & ${r['F1']:.1f}$ & ${r['Cov']:.1f}$ & ${r['A@C']:.1f}$")
        else:
            row_parts.append("-- & -- & -- & -- & --")
    print(f"{baseline} & " + " & ".join(row_parts) + " \\\\")
