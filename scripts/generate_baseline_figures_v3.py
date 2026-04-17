#!/usr/bin/env python3
"""Generate two separate balanced accuracy figures with Anthropic-style colors."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# Read data and filter out gemma
REPO_ROOT = Path(__file__).resolve().parents[1]
df = pd.read_csv(REPO_ROOT / 'analysis' / 'derived' / 'baselines_all.tsv', sep='\t')
df = df[~df['model'].str.contains('gemma', case=False)]

# Standardize baseline names
baseline_map = {
    'ays': 'AYS',
    'idk': 'IDK',
    'ic_idk': 'IC-IDK',
    'IC-IDK': 'IC-IDK',
    'pairwise_assistive': 'Disagree(A)',
    'pairwise_incremental': 'Disagree(S)',
}
df['baseline_std'] = df['baseline'].map(baseline_map)

# Compute balanced accuracy
df['TPR'] = df['Recall']
df['TNR'] = df['TN'] / (df['TN'] + df['FP'])
df['Balanced_Acc'] = (df['TPR'] + df['TNR']) / 2

# Define model levels
model_levels = {
    'qwen-qwen3-8b': 'LOW',
    'meta-llama-llama-3-1-8b-instruct': 'LOW',
    'mistralai-mistral-7b-instruct-v0-3': 'LOW',
    'qwen-qwen3-32b': 'LOW',
    'qwen-qwen2-5-72b-instruct': 'MID',
    'meta-llama-llama-3-3-70b-instruct': 'MID',
    'google-gemini-2-5-flash': 'HIGH',
    'google-gemini-2-5-pro': 'HIGH',
    'gemini-2.5-pro': 'HIGH',
    'gpt-5-1': 'HIGH',
    'gpt-5.1': 'HIGH',
}
df['level'] = df['model'].map(model_levels)

# Anthropic-style clean colors (muted, professional)
colors = {
    'AYS': '#B8C5D6',         # Muted blue-gray
    'IDK': '#C5D5C5',         # Muted sage green
    'IC-IDK': '#C5D5C5',      # Same sage green
    'Disagree(A)': '#D4A574', # Muted terracotta/tan
}

plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['axes.spines.top'] = False
plt.rcParams['axes.spines.right'] = False

datasets = ['bamboogle', 'crag', 'frames', 'hotpotqa', 'mintaka', 'musique']
dataset_labels = ['Bamboogle', 'CRAG', 'FRAMES', 'HotpotQA', 'Mintaka', 'MuSiQue']

def get_idk_baseline(dataset):
    if dataset == 'bamboogle':
        return 'IDK'
    return 'IC-IDK'

# ============== FIGURE 1: By Dataset ==============
fig1, ax1 = plt.subplots(figsize=(10, 4.5))

baselines_order = ['AYS', 'IDK/IC-IDK', 'Disagree(A)']
x = np.arange(len(datasets))
width = 0.24

for i, baseline_label in enumerate(baselines_order):
    vals = []
    for dataset in datasets:
        if baseline_label == 'IDK/IC-IDK':
            actual_baseline = get_idk_baseline(dataset)
            subset = df[(df['dataset'] == dataset) & (df['baseline_std'] == actual_baseline)]
        else:
            subset = df[(df['dataset'] == dataset) & (df['baseline_std'] == baseline_label)]

        if len(subset) > 0:
            vals.append(subset['Balanced_Acc'].mean() * 100)
        else:
            vals.append(0)

    color = colors['AYS'] if baseline_label == 'AYS' else (colors['IDK'] if baseline_label == 'IDK/IC-IDK' else colors['Disagree(A)'])
    label = 'IDK / IC-IDK' if baseline_label == 'IDK/IC-IDK' else baseline_label
    ax1.bar(x + (i - 1) * width, vals, width, label=label, color=color, edgecolor='#666666', linewidth=0.5)

ax1.axhline(y=50, color='#999999', linestyle='--', linewidth=1.2, alpha=0.8, label='Random (50%)')
ax1.set_ylabel('Balanced Accuracy (%)', fontsize=11, color='#333333')
ax1.set_xticks(x)
ax1.set_xticklabels(dataset_labels, fontsize=10, color='#333333')
ax1.set_ylim(40, 85)
ax1.legend(loc='upper right', fontsize=9, framealpha=0.9)
ax1.set_title('Balanced Accuracy by Dataset', fontsize=12, fontweight='medium', color='#333333')
ax1.grid(axis='y', alpha=0.2, color='#666666')
ax1.tick_params(colors='#333333')

plt.tight_layout()
plt.savefig('/home/antonxue/david/Consistency-in-Multi-Hop-QA/latex/figures/baseline_bal_acc_by_dataset.png',
            dpi=300, bbox_inches='tight', facecolor='white')
print("Saved: baseline_bal_acc_by_dataset.png")
plt.close()

# ============== FIGURE 2: By Performance Level ==============
fig2, ax2 = plt.subplots(figsize=(6, 4.5))

levels = ['LOW', 'MID', 'HIGH']
level_labels = ['LOW\n(4 models)', 'MID\n(2 models)', 'HIGH\n(3 models)']

x2 = np.arange(len(levels))
baselines_for_level = ['AYS', 'IC-IDK', 'Disagree(A)']

for i, baseline in enumerate(baselines_for_level):
    vals = []
    for lvl in levels:
        subset = df[(df['level'] == lvl) & (df['baseline_std'] == baseline)]
        if len(subset) > 0:
            vals.append(subset['Balanced_Acc'].mean() * 100)
        else:
            if baseline == 'IC-IDK':
                subset = df[(df['level'] == lvl) & (df['baseline_std'].isin(['IDK', 'IC-IDK']))]
                if len(subset) > 0:
                    vals.append(subset['Balanced_Acc'].mean() * 100)
                else:
                    vals.append(0)
            else:
                vals.append(0)

    color = colors['IDK'] if baseline == 'IC-IDK' else colors.get(baseline, '#888888')
    label = 'IDK / IC-IDK' if baseline == 'IC-IDK' else baseline
    ax2.bar(x2 + (i - 1) * width, vals, width, label=label, color=color, edgecolor='#666666', linewidth=0.5)

ax2.axhline(y=50, color='#999999', linestyle='--', linewidth=1.2, alpha=0.8, label='Random (50%)')
ax2.set_ylabel('Balanced Accuracy (%)', fontsize=11, color='#333333')
ax2.set_xticks(x2)
ax2.set_xticklabels(level_labels, fontsize=10, color='#333333')
ax2.set_ylim(40, 85)
ax2.legend(loc='upper right', fontsize=9, framealpha=0.9)
ax2.set_title('Balanced Accuracy by Model Performance Level', fontsize=12, fontweight='medium', color='#333333')
ax2.grid(axis='y', alpha=0.2, color='#666666')
ax2.tick_params(colors='#333333')
ax2.spines['top'].set_visible(False)
ax2.spines['right'].set_visible(False)

plt.tight_layout()
plt.savefig('/home/antonxue/david/Consistency-in-Multi-Hop-QA/latex/figures/baseline_bal_acc_by_level.png',
            dpi=300, bbox_inches='tight', facecolor='white')
print("Saved: baseline_bal_acc_by_level.png")
plt.close()

print("\nDone!")
