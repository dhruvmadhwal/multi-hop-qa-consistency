#!/usr/bin/env python3
"""Generate two-panel balanced accuracy figure excluding gemma."""

import matplotlib.pyplot as plt
import numpy as np
import json

# Load the computed data
with open('/home/antonxue/david/multi-hop-qa-consistency/analysis/derived/baseline_summary_no_gemma.json', 'r') as f:
    data = json.load(f)

fig_data = data['figure_data']

# Create figure with two panels
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.5))

# Colors
colors = {'AYS': '#4C72B0', 'Disagree(A)': '#55A868', 'Disagree(S)': '#C44E52'}

# Panel (a): By dataset
datasets = ['bamboogle', 'crag', 'frames', 'hotpotqa', 'mintaka', 'musique']
dataset_labels = ['Bamboogle', 'CRAG', 'FRAMES', 'HotpotQA', 'Mintaka', 'MuSiQue']
baselines = ['AYS', 'Disagree(A)', 'Disagree(S)']

x = np.arange(len(datasets))
width = 0.25

for i, baseline in enumerate(baselines):
    vals = [fig_data['by_dataset'][d].get(baseline, 0) for d in datasets]
    ax1.bar(x + (i - 1) * width, vals, width, label=baseline, color=colors[baseline])

ax1.axhline(y=50, color='gray', linestyle='--', linewidth=1, alpha=0.7, label='Random (50%)')
ax1.set_ylabel('Balanced Accuracy (%)', fontsize=11)
ax1.set_xlabel('')
ax1.set_xticks(x)
ax1.set_xticklabels(dataset_labels, fontsize=10)
ax1.set_ylim(40, 85)
ax1.legend(loc='upper right', fontsize=9)
ax1.set_title('(a) By Dataset', fontsize=12, fontweight='bold')
ax1.grid(axis='y', alpha=0.3)

# Panel (b): By performance level
levels = ['LOW', 'MID', 'HIGH']
level_labels = ['LOW\n(4 models)', 'MID\n(2 models)', 'HIGH\n(3 models)']  # 9 total models

x2 = np.arange(len(levels))

for i, baseline in enumerate(baselines):
    vals = [fig_data['by_level'][lvl].get(baseline, 0) for lvl in levels]
    ax2.bar(x2 + (i - 1) * width, vals, width, label=baseline, color=colors[baseline])

ax2.axhline(y=50, color='gray', linestyle='--', linewidth=1, alpha=0.7, label='Random (50%)')
ax2.set_ylabel('Balanced Accuracy (%)', fontsize=11)
ax2.set_xlabel('')
ax2.set_xticks(x2)
ax2.set_xticklabels(level_labels, fontsize=10)
ax2.set_ylim(40, 85)
ax2.legend(loc='upper right', fontsize=9)
ax2.set_title('(b) By Model Performance Level', fontsize=12, fontweight='bold')
ax2.grid(axis='y', alpha=0.3)

plt.tight_layout()
plt.savefig('/home/antonxue/david/Consistency-in-Multi-Hop-QA/latex/figures/baseline_balanced_acc.png',
            dpi=300, bbox_inches='tight')
print("Saved figure to latex/figures/baseline_balanced_acc.png")
