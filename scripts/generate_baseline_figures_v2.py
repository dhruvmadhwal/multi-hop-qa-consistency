#!/usr/bin/env python3
"""Generate two separate balanced accuracy figures with better colors."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# Read data and filter out gemma
df = pd.read_csv('/home/antonxue/david/multi-hop-qa-consistency/baselines_all.tsv', sep='\t')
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

# Lighter, more pleasant colors
colors = {
    'AYS': '#7FB3D5',        # Light blue
    'IDK': '#A9DFBF',        # Light green
    'IC-IDK': '#A9DFBF',     # Light green (same as IDK)
    'Disagree(A)': '#F5B7B1', # Light coral/pink
}

datasets = ['bamboogle', 'crag', 'frames', 'hotpotqa', 'mintaka', 'musique']
dataset_labels = ['Bamboogle', 'CRAG', 'FRAMES', 'HotpotQA', 'Mintaka', 'MuSiQue']

# For each dataset, decide which IDK variant to use
# Bamboogle uses IDK, others use IC-IDK
def get_idk_baseline(dataset):
    if dataset == 'bamboogle':
        return 'IDK'
    return 'IC-IDK'

# ============== FIGURE 1: By Dataset ==============
fig1, ax1 = plt.subplots(figsize=(10, 5))

baselines_order = ['AYS', 'IDK/IC-IDK', 'Disagree(A)']
x = np.arange(len(datasets))
width = 0.25

for i, baseline_label in enumerate(baselines_order):
    vals = []
    bar_colors = []
    for dataset in datasets:
        if baseline_label == 'IDK/IC-IDK':
            actual_baseline = get_idk_baseline(dataset)
            subset = df[(df['dataset'] == dataset) & (df['baseline_std'] == actual_baseline)]
            bar_colors.append(colors['IDK'])
        else:
            subset = df[(df['dataset'] == dataset) & (df['baseline_std'] == baseline_label)]
            bar_colors.append(colors[baseline_label])

        if len(subset) > 0:
            vals.append(subset['Balanced_Acc'].mean() * 100)
        else:
            vals.append(0)

    # Use the first color for the legend
    ax1.bar(x + (i - 1) * width, vals, width,
            label=baseline_label if baseline_label != 'IDK/IC-IDK' else 'IDK / IC-IDK',
            color=colors['AYS'] if baseline_label == 'AYS' else (colors['IDK'] if baseline_label == 'IDK/IC-IDK' else colors['Disagree(A)']),
            edgecolor='gray', linewidth=0.5)

ax1.axhline(y=50, color='gray', linestyle='--', linewidth=1.5, alpha=0.7, label='Random (50%)')
ax1.set_ylabel('Balanced Accuracy (%)', fontsize=12)
ax1.set_xticks(x)
ax1.set_xticklabels(dataset_labels, fontsize=11)
ax1.set_ylim(40, 85)
ax1.legend(loc='upper right', fontsize=10)
ax1.set_title('Balanced Accuracy by Dataset', fontsize=13, fontweight='bold')
ax1.grid(axis='y', alpha=0.3)
ax1.spines['top'].set_visible(False)
ax1.spines['right'].set_visible(False)

plt.tight_layout()
plt.savefig('/home/antonxue/david/Consistency-in-Multi-Hop-QA/latex/figures/baseline_bal_acc_by_dataset.png',
            dpi=300, bbox_inches='tight', facecolor='white')
print("Saved: baseline_bal_acc_by_dataset.png")
plt.close()

# ============== FIGURE 2: By Performance Level ==============
fig2, ax2 = plt.subplots(figsize=(7, 5))

levels = ['LOW', 'MID', 'HIGH']
level_labels = ['LOW\n(4 models)', 'MID\n(2 models)', 'HIGH\n(3 models)']

x2 = np.arange(len(levels))
baselines_for_level = ['AYS', 'IC-IDK', 'Disagree(A)']  # Use IC-IDK for level comparison

for i, baseline in enumerate(baselines_for_level):
    vals = []
    for lvl in levels:
        subset = df[(df['level'] == lvl) & (df['baseline_std'] == baseline)]
        if len(subset) > 0:
            vals.append(subset['Balanced_Acc'].mean() * 100)
        else:
            # For IDK/IC-IDK, combine both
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
    ax2.bar(x2 + (i - 1) * width, vals, width, label=label, color=color,
            edgecolor='gray', linewidth=0.5)

ax2.axhline(y=50, color='gray', linestyle='--', linewidth=1.5, alpha=0.7, label='Random (50%)')
ax2.set_ylabel('Balanced Accuracy (%)', fontsize=12)
ax2.set_xticks(x2)
ax2.set_xticklabels(level_labels, fontsize=11)
ax2.set_ylim(40, 85)
ax2.legend(loc='upper right', fontsize=10)
ax2.set_title('Balanced Accuracy by Model Performance Level', fontsize=13, fontweight='bold')
ax2.grid(axis='y', alpha=0.3)
ax2.spines['top'].set_visible(False)
ax2.spines['right'].set_visible(False)

plt.tight_layout()
plt.savefig('/home/antonxue/david/Consistency-in-Multi-Hop-QA/latex/figures/baseline_bal_acc_by_level.png',
            dpi=300, bbox_inches='tight', facecolor='white')
print("Saved: baseline_bal_acc_by_level.png")
plt.close()

print("\nDone! Two separate figures created.")
