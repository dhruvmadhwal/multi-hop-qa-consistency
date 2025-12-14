# Baseline Evaluation Results

Source: analysis/derived/baseline_summary.json

## bamboogle — google-gemini-2-5-flash

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 5 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 | results/baselines/bamboogle/google-gemini-2-5-flash/bamboogle_ays.json |
| pairwise_assistive | 5 | 0.600 |  | 0.400 | 1.000 | 0.400 | 0.571 | results/baselines/bamboogle/google-gemini-2-5-flash/bamboogle_pairwise_assistive.json |
| pairwise_incremental | 5 | 0.800 |  | 0.200 | 1.000 | 0.200 | 0.333 | results/baselines/bamboogle/google-gemini-2-5-flash/bamboogle_pairwise_incremental.json |
| pairwise_model_generated | 5 | 0.800 |  | 0.200 | 1.000 | 0.200 | 0.333 | results/baselines/bamboogle/google-gemini-2-5-flash/bamboogle_pairwise_model_generated.json |
| self_consistency | 5 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 | results/baselines/bamboogle/google-gemini-2-5-flash/bamboogle_self_consistency.json |

## crag — google-gemini-2-5-flash

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 5 | 0.600 | 0.667 | 0.400 | 1.000 | 0.667 | 0.800 | results/baselines/crag/google-gemini-2-5-flash/crag_ays.json |
| ic_idk | 5 | 0.800 | 1.000 | 0.800 | 1.000 | 1.000 | 1.000 | results/baselines/crag/google-gemini-2-5-flash/crag_ic_idk.json |
| pairwise_assistive | 5 | 0.800 | 0.750 | 0.600 | 1.000 | 0.500 | 0.667 | results/baselines/crag/google-gemini-2-5-flash/crag_pairwise_assistive.json |
| pairwise_incremental | 5 | 0.600 | 1.000 | 0.600 | 1.000 | 1.000 | 1.000 | results/baselines/crag/google-gemini-2-5-flash/crag_pairwise_incremental.json |
| pairwise_model_generated | 5 | 0.800 | 0.750 | 0.600 | 1.000 | 0.500 | 0.667 | results/baselines/crag/google-gemini-2-5-flash/crag_pairwise_model_generated.json |
| self_consistency | 5 | 0.600 | 0.667 | 0.400 | 1.000 | 0.667 | 0.800 | results/baselines/crag/google-gemini-2-5-flash/crag_self_consistency.json |

## hotpotqa — google-gemini-2-5-flash

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 5 | 1.000 | 0.800 | 0.800 | 0.000 | 0.000 | 0.000 | results/baselines/hotpotqa/google-gemini-2-5-flash/hotpotqa_ays.json |
| ic_idk | 5 | 1.000 | 0.800 | 0.800 | 0.000 | 0.000 | 0.000 | results/baselines/hotpotqa/google-gemini-2-5-flash/hotpotqa_ic_idk.json |
| pairwise_assistive | 5 | 0.400 | 1.000 | 0.400 | 0.333 | 1.000 | 0.500 | results/baselines/hotpotqa/google-gemini-2-5-flash/hotpotqa_pairwise_assistive.json |
| pairwise_incremental | 5 | 0.600 | 1.000 | 0.600 | 0.500 | 1.000 | 0.667 | results/baselines/hotpotqa/google-gemini-2-5-flash/hotpotqa_pairwise_incremental.json |
| pairwise_model_generated | 5 | 0.400 | 1.000 | 0.400 | 0.333 | 1.000 | 0.500 | results/baselines/hotpotqa/google-gemini-2-5-flash/hotpotqa_pairwise_model_generated.json |
| self_consistency | 5 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 | results/baselines/hotpotqa/google-gemini-2-5-flash/hotpotqa_self_consistency.json |

## mintaka — google-gemini-2-5-flash

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.860 | 0.880 | 0.757 | 0.548 | 0.426 | 0.479 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_ays.json |
| ic_idk | 300 | 0.953 | 0.850 | 0.810 | 1.000 | 0.246 | 0.394 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.860 | 0.888 | 0.763 | 0.571 | 0.453 | 0.505 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.883 | 0.860 | 0.760 | 0.543 | 0.339 | 0.418 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.847 | 0.858 | 0.727 | 0.370 | 0.321 | 0.343 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.940 | 0.833 | 0.783 | 0.278 | 0.096 | 0.143 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_self_consistency.json |

## mintaka — google-gemini-2-5-pro

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.883 | 0.864 | 0.763 | 0.429 | 0.294 | 0.349 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_ays.json |
| ic_idk | 300 | 0.943 | 0.862 | 0.813 | 1.000 | 0.304 | 0.466 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.907 | 0.864 | 0.783 | 0.500 | 0.275 | 0.354 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.920 | 0.859 | 0.790 | 0.667 | 0.291 | 0.405 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.577 | 0.838 | 0.483 | 0.197 | 0.472 | 0.278 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.983 | 0.861 | 0.847 | 0.800 | 0.089 | 0.160 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_self_consistency.json |

## mintaka — google-gemma-3-4b-it

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.693 | 0.231 | 0.160 | 0.913 | 0.344 | 0.500 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_ays.json |
| ic_idk | 300 | 0.830 | 0.249 | 0.207 | 1.000 | 0.214 | 0.353 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.977 | 0.191 | 0.187 | 1.000 | 0.029 | 0.056 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 1.000 | 0.187 | 0.187 | 0.000 | 0.000 | 0.000 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.997 | 0.184 | 0.183 | 0.000 | 0.000 | 0.000 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.987 | 0.193 | 0.190 | 1.000 | 0.017 | 0.032 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_self_consistency.json |

## mintaka — meta-llama-llama-3-1-8b-instruct

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.570 | 0.468 | 0.267 | 0.876 | 0.554 | 0.679 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_ays.json |
| ic_idk | 300 | 0.943 | 0.406 | 0.383 | 1.000 | 0.092 | 0.168 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.420 | 0.619 | 0.260 | 0.897 | 0.765 | 0.825 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.440 | 0.606 | 0.267 | 0.905 | 0.745 | 0.817 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.293 | 0.602 | 0.177 | 0.797 | 0.828 | 0.812 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.947 | 0.345 | 0.327 | 1.000 | 0.079 | 0.147 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_self_consistency.json |

## mintaka — meta-llama-llama-3-3-70b-instruct

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.793 | 0.693 | 0.550 | 1.000 | 0.459 | 0.629 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_ays.json |
| ic_idk | 300 | 0.570 | 0.684 | 0.390 | 1.000 | 0.705 | 0.827 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.647 | 0.820 | 0.530 | 0.802 | 0.708 | 0.752 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.617 | 0.860 | 0.530 | 0.991 | 0.814 | 0.894 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.640 | 0.849 | 0.543 | 1.000 | 0.788 | 0.882 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.980 | 0.616 | 0.603 | 0.833 | 0.042 | 0.081 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_self_consistency.json |

## mintaka — mistralai-mistral-7b-instruct-v0-3

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.780 | 0.453 | 0.353 | 1.000 | 0.340 | 0.508 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_ays.json |
| ic_idk | 300 | 0.853 | 0.496 | 0.423 | 1.000 | 0.254 | 0.406 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.930 | 0.416 | 0.387 | 0.952 | 0.109 | 0.196 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 1.000 | 0.390 | 0.390 | 0.000 | 0.000 | 0.000 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.987 | 0.395 | 0.390 | 1.000 | 0.022 | 0.043 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.910 | 0.432 | 0.393 | 0.963 | 0.144 | 0.250 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_self_consistency.json |

## mintaka — qwen-qwen2-5-72b-instruct

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.563 | 0.680 | 0.383 | 1.000 | 0.708 | 0.829 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_ays.json |
| ic_idk | 300 | 0.823 | 0.538 | 0.443 | 1.000 | 0.317 | 0.482 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.560 | 0.786 | 0.440 | 0.826 | 0.752 | 0.787 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.550 | 0.788 | 0.433 | 0.815 | 0.759 | 0.786 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.530 | 0.830 | 0.440 | 0.837 | 0.814 | 0.825 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.907 | 0.548 | 0.497 | 0.679 | 0.134 | 0.224 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_self_consistency.json |

## mintaka — qwen-qwen3-8b

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.517 | 0.374 | 0.193 | 0.903 | 0.575 | 0.702 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_ays.json |
| ic_idk | 300 | 0.707 | 0.222 | 0.157 | 1.000 | 0.348 | 0.516 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.307 | 0.533 | 0.163 | 0.889 | 0.811 | 0.849 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.377 | 0.434 | 0.163 | 0.877 | 0.719 | 0.790 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.270 | 0.518 | 0.140 | 0.863 | 0.829 | 0.846 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.923 | 0.260 | 0.240 | 0.957 | 0.097 | 0.176 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_self_consistency.json |

## Averages by baseline

| dataset | baseline | models | coverage | acc_at_cov | overall_acc | precision | recall | f1 |
|---|---|---|---|---|---|---|---|---|
| bamboogle | ays | 1 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| bamboogle | pairwise_assistive | 1 | 0.600 |  | 0.400 | 1.000 | 0.400 | 0.571 |
| bamboogle | pairwise_incremental | 1 | 0.800 |  | 0.200 | 1.000 | 0.200 | 0.333 |
| bamboogle | pairwise_model_generated | 1 | 0.800 |  | 0.200 | 1.000 | 0.200 | 0.333 |
| bamboogle | self_consistency | 1 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| crag | ays | 1 | 0.600 | 0.667 | 0.400 | 1.000 | 0.667 | 0.800 |
| crag | ic_idk | 1 | 0.800 | 1.000 | 0.800 | 1.000 | 1.000 | 1.000 |
| crag | pairwise_assistive | 1 | 0.800 | 0.750 | 0.600 | 1.000 | 0.500 | 0.667 |
| crag | pairwise_incremental | 1 | 0.600 | 1.000 | 0.600 | 1.000 | 1.000 | 1.000 |
| crag | pairwise_model_generated | 1 | 0.800 | 0.750 | 0.600 | 1.000 | 0.500 | 0.667 |
| crag | self_consistency | 1 | 0.600 | 0.667 | 0.400 | 1.000 | 0.667 | 0.800 |
| hotpotqa | ays | 1 | 1.000 | 0.800 | 0.800 | 0.000 | 0.000 | 0.000 |
| hotpotqa | ic_idk | 1 | 1.000 | 0.800 | 0.800 | 0.000 | 0.000 | 0.000 |
| hotpotqa | pairwise_assistive | 1 | 0.400 | 1.000 | 0.400 | 0.333 | 1.000 | 0.500 |
| hotpotqa | pairwise_incremental | 1 | 0.600 | 1.000 | 0.600 | 0.500 | 1.000 | 0.667 |
| hotpotqa | pairwise_model_generated | 1 | 0.400 | 1.000 | 0.400 | 0.333 | 1.000 | 0.500 |
| hotpotqa | self_consistency | 1 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| mintaka | ays | 8 | 0.707 | 0.580 | 0.428 | 0.834 | 0.463 | 0.584 |
| mintaka | ic_idk | 8 | 0.828 | 0.538 | 0.453 | 1.000 | 0.310 | 0.451 |
| mintaka | pairwise_assistive | 8 | 0.701 | 0.639 | 0.439 | 0.805 | 0.488 | 0.541 |
| mintaka | pairwise_incremental | 8 | 0.723 | 0.623 | 0.440 | 0.600 | 0.458 | 0.514 |
| mintaka | pairwise_model_generated | 8 | 0.643 | 0.634 | 0.385 | 0.633 | 0.509 | 0.504 |
| mintaka | self_consistency | 8 | 0.947 | 0.511 | 0.485 | 0.814 | 0.087 | 0.152 |
