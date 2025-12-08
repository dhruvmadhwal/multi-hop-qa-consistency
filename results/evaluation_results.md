# Baseline Evaluation Results

Source: analysis/derived/baseline_summary.json

## mintaka — google-gemini-2-5-flash

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.860 | 0.880 | 0.757 | 0.548 | 0.426 | 0.479 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_ays.json |
| ic_idk | 300 | 0.953 | 0.850 | 0.810 | 1.000 | 0.246 | 0.394 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.850 | 0.890 | 0.757 | 0.556 | 0.472 | 0.510 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.867 | 0.865 | 0.750 | 0.525 | 0.375 | 0.438 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.820 | 0.870 | 0.713 | 0.389 | 0.396 | 0.393 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.940 | 0.862 | 0.810 | 0.278 | 0.114 | 0.161 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_self_consistency.json |

## mintaka — google-gemini-2-5-pro

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.883 | 0.864 | 0.763 | 0.429 | 0.294 | 0.349 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_ays.json |
| ic_idk | 300 | 0.943 | 0.862 | 0.813 | 1.000 | 0.304 | 0.466 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.893 | 0.877 | 0.783 | 0.562 | 0.353 | 0.434 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.903 | 0.871 | 0.787 | 0.690 | 0.364 | 0.476 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.557 | 0.868 | 0.483 | 0.233 | 0.585 | 0.333 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.983 | 0.854 | 0.840 | 0.800 | 0.085 | 0.154 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_self_consistency.json |

## mintaka — google-gemma-3-4b-it

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.693 | 0.231 | 0.160 | 0.913 | 0.344 | 0.500 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_ays.json |
| ic_idk | 300 | 0.830 | 0.249 | 0.207 | 1.000 | 0.214 | 0.353 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.963 | 0.190 | 0.183 | 0.909 | 0.041 | 0.078 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.977 | 0.188 | 0.183 | 0.857 | 0.025 | 0.048 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.990 | 0.185 | 0.183 | 0.667 | 0.008 | 0.016 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.987 | 0.193 | 0.190 | 1.000 | 0.017 | 0.032 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_self_consistency.json |

## mintaka — meta-llama-llama-3-1-8b-instruct

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.570 | 0.468 | 0.267 | 0.876 | 0.554 | 0.679 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_ays.json |
| ic_idk | 300 | 0.943 | 0.406 | 0.383 | 1.000 | 0.092 | 0.168 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.403 | 0.612 | 0.247 | 0.877 | 0.770 | 0.820 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.423 | 0.622 | 0.263 | 0.902 | 0.765 | 0.828 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.287 | 0.605 | 0.173 | 0.794 | 0.833 | 0.813 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.963 | 0.339 | 0.327 | 1.000 | 0.054 | 0.103 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_self_consistency.json |

## mintaka — meta-llama-llama-3-3-70b-instruct

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.793 | 0.693 | 0.550 | 1.000 | 0.459 | 0.629 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_ays.json |
| ic_idk | 300 | 0.570 | 0.684 | 0.390 | 1.000 | 0.705 | 0.827 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.630 | 0.825 | 0.520 | 0.784 | 0.725 | 0.753 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.620 | 0.860 | 0.533 | 1.000 | 0.814 | 0.898 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.640 | 0.849 | 0.543 | 1.000 | 0.788 | 0.882 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.983 | 0.590 | 0.580 | 1.000 | 0.040 | 0.076 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_self_consistency.json |

## mintaka — mistralai-mistral-7b-instruct-v0-3

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.780 | 0.453 | 0.353 | 1.000 | 0.340 | 0.508 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_ays.json |
| ic_idk | 300 | 0.853 | 0.496 | 0.423 | 1.000 | 0.254 | 0.406 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.877 | 0.430 | 0.377 | 0.892 | 0.180 | 0.300 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.947 | 0.394 | 0.373 | 0.688 | 0.060 | 0.111 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.923 | 0.394 | 0.363 | 0.652 | 0.082 | 0.146 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.967 | 0.407 | 0.393 | 1.000 | 0.055 | 0.104 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_self_consistency.json |

## mintaka — qwen-qwen2-5-72b-instruct

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.563 | 0.680 | 0.383 | 1.000 | 0.708 | 0.829 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_ays.json |
| ic_idk | 300 | 0.823 | 0.538 | 0.443 | 1.000 | 0.317 | 0.482 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.553 | 0.783 | 0.433 | 0.813 | 0.752 | 0.781 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.550 | 0.788 | 0.433 | 0.815 | 0.759 | 0.786 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.527 | 0.829 | 0.437 | 0.831 | 0.814 | 0.822 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.907 | 0.555 | 0.503 | 1.000 | 0.188 | 0.316 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_self_consistency.json |

## mintaka — qwen-qwen3-8b

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.517 | 0.374 | 0.193 | 0.903 | 0.575 | 0.702 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_ays.json |
| ic_idk | 300 | 0.707 | 0.222 | 0.157 | 1.000 | 0.348 | 0.516 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.303 | 0.538 | 0.163 | 0.890 | 0.816 | 0.851 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.373 | 0.438 | 0.163 | 0.878 | 0.724 | 0.793 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.267 | 0.525 | 0.140 | 0.864 | 0.833 | 0.848 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.933 | 0.257 | 0.240 | 0.950 | 0.084 | 0.154 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_self_consistency.json |

## Averages by baseline

| dataset | baseline | models | coverage | acc_at_cov | overall_acc | precision | recall | f1 |
|---|---|---|---|---|---|---|---|---|
| mintaka | ays | 8 | 0.707 | 0.580 | 0.428 | 0.834 | 0.463 | 0.584 |
| mintaka | ic_idk | 8 | 0.828 | 0.538 | 0.453 | 1.000 | 0.310 | 0.451 |
| mintaka | pairwise_assistive | 8 | 0.684 | 0.643 | 0.433 | 0.785 | 0.513 | 0.566 |
| mintaka | pairwise_incremental | 8 | 0.708 | 0.628 | 0.436 | 0.794 | 0.486 | 0.547 |
| mintaka | pairwise_model_generated | 8 | 0.626 | 0.641 | 0.380 | 0.679 | 0.542 | 0.532 |
| mintaka | self_consistency | 8 | 0.958 | 0.507 | 0.485 | 0.878 | 0.079 | 0.138 |

## Averages by model

| dataset | model | baselines | coverage | acc_at_cov | overall_acc | precision | recall | f1 |
|---|---|---|---|---|---|---|---|---|
| mintaka | google-gemini-2-5-flash | 6 | 0.882 | 0.869 | 0.766 | 0.549 | 0.338 | 0.396 |
| mintaka | google-gemini-2-5-pro | 6 | 0.861 | 0.866 | 0.745 | 0.619 | 0.331 | 0.369 |
| mintaka | google-gemma-3-4b-it | 6 | 0.907 | 0.206 | 0.184 | 0.891 | 0.108 | 0.171 |
| mintaka | meta-llama-llama-3-1-8b-instruct | 6 | 0.598 | 0.509 | 0.277 | 0.908 | 0.511 | 0.569 |
| mintaka | meta-llama-llama-3-3-70b-instruct | 6 | 0.706 | 0.750 | 0.519 | 0.964 | 0.589 | 0.677 |
| mintaka | mistralai-mistral-7b-instruct-v0-3 | 6 | 0.891 | 0.429 | 0.381 | 0.872 | 0.162 | 0.262 |
| mintaka | qwen-qwen2-5-72b-instruct | 6 | 0.654 | 0.696 | 0.439 | 0.910 | 0.590 | 0.669 |
| mintaka | qwen-qwen3-8b | 6 | 0.517 | 0.392 | 0.176 | 0.914 | 0.563 | 0.644 |

## Mintaka visualizations

![Mintaka average performance by model (overall accuracy and F1, averaged across baselines)](evaluation/mintaka_average_by_model.png)

![Mintaka model × baseline heatmaps (overall accuracy and F1)](evaluation/mintaka_model_heatmaps.png)
