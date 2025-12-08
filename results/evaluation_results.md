# Baseline Evaluation Results

Source: analysis/derived/baseline_summary.json

## mintaka — google-gemini-2-5-flash

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.860 | 0.548 | 0.833 | 0.548 | 0.426 | 0.479 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_ays.json |
| ic_idk | 300 | 0.953 | 1.000 | 0.857 | 1.000 | 0.246 | 0.394 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.850 | 0.556 | 0.840 | 0.556 | 0.472 | 0.510 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.867 | 0.525 | 0.820 | 0.525 | 0.375 | 0.438 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.820 | 0.389 | 0.783 | 0.389 | 0.396 | 0.393 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.940 | 0.278 | 0.827 | 0.278 | 0.114 | 0.161 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_self_consistency.json |
| self_reflection | 300 | 0.973 | 0.250 | 0.813 | 0.250 | 0.038 | 0.067 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_self_reflection.json |

## mintaka — google-gemini-2-5-pro

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.883 | 0.429 | 0.813 | 0.429 | 0.294 | 0.349 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_ays.json |
| ic_idk | 300 | 0.943 | 1.000 | 0.870 | 1.000 | 0.304 | 0.466 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.893 | 0.562 | 0.843 | 0.562 | 0.353 | 0.434 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.903 | 0.690 | 0.853 | 0.690 | 0.364 | 0.476 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.557 | 0.233 | 0.587 | 0.233 | 0.585 | 0.333 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.983 | 0.800 | 0.853 | 0.800 | 0.085 | 0.154 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_self_consistency.json |
| self_reflection | 300 | 0.997 | 1.000 | 0.840 | 1.000 | 0.020 | 0.040 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_self_reflection.json |

## mintaka — google-gemma-3-4b-it

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.693 | 0.913 | 0.440 | 0.913 | 0.344 | 0.500 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_ays.json |
| ic_idk | 300 | 0.830 | 1.000 | 0.377 | 1.000 | 0.214 | 0.353 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.963 | 0.909 | 0.217 | 0.909 | 0.041 | 0.078 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.977 | 0.857 | 0.203 | 0.857 | 0.025 | 0.048 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.990 | 0.667 | 0.190 | 0.667 | 0.008 | 0.016 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.987 | 1.000 | 0.203 | 1.000 | 0.017 | 0.032 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_self_consistency.json |
| self_reflection | 300 | 0.980 | 0.833 | 0.203 | 0.833 | 0.021 | 0.040 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_self_reflection.json |

## mintaka — meta-llama-llama-3-1-8b-instruct

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.570 | 0.876 | 0.643 | 0.876 | 0.554 | 0.679 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_ays.json |
| ic_idk | 300 | 0.943 | 1.000 | 0.440 | 1.000 | 0.092 | 0.168 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.403 | 0.877 | 0.770 | 0.877 | 0.770 | 0.820 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.423 | 0.902 | 0.783 | 0.902 | 0.765 | 0.828 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.287 | 0.794 | 0.740 | 0.794 | 0.833 | 0.813 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.963 | 1.000 | 0.363 | 1.000 | 0.054 | 0.103 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_self_consistency.json |
| self_reflection | 300 | 0.983 | 1.000 | 0.343 | 1.000 | 0.025 | 0.048 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_self_reflection.json |

## mintaka — meta-llama-llama-3-3-70b-instruct

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.793 | 1.000 | 0.757 | 1.000 | 0.459 | 0.629 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_ays.json |
| ic_idk | 300 | 0.570 | 1.000 | 0.820 | 1.000 | 0.705 | 0.827 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.630 | 0.784 | 0.810 | 0.784 | 0.725 | 0.753 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.620 | 1.000 | 0.913 | 1.000 | 0.814 | 0.898 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.640 | 1.000 | 0.903 | 1.000 | 0.788 | 0.882 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.983 | 1.000 | 0.597 | 1.000 | 0.040 | 0.076 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_self_consistency.json |
| self_reflection | 300 | 0.993 | 1.000 | 0.763 | 1.000 | 0.027 | 0.053 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_self_reflection.json |

## mintaka — mistralai-mistral-7b-instruct-v0-3

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.780 | 1.000 | 0.573 | 1.000 | 0.340 | 0.508 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_ays.json |
| ic_idk | 300 | 0.853 | 1.000 | 0.570 | 1.000 | 0.254 | 0.406 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.877 | 0.892 | 0.487 | 0.892 | 0.180 | 0.300 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.947 | 0.688 | 0.410 | 0.688 | 0.060 | 0.111 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.923 | 0.652 | 0.413 | 0.652 | 0.082 | 0.146 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.967 | 1.000 | 0.427 | 1.000 | 0.055 | 0.104 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_self_consistency.json |
| self_reflection | 300 | 0.963 | 1.000 | 0.573 | 1.000 | 0.079 | 0.147 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_self_reflection.json |

## mintaka — qwen-qwen2-5-72b-instruct

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.563 | 1.000 | 0.820 | 1.000 | 0.708 | 0.829 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_ays.json |
| ic_idk | 300 | 0.823 | 1.000 | 0.620 | 1.000 | 0.317 | 0.482 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.553 | 0.813 | 0.797 | 0.813 | 0.752 | 0.781 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.550 | 0.815 | 0.800 | 0.815 | 0.759 | 0.786 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.527 | 0.831 | 0.830 | 0.831 | 0.814 | 0.822 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.907 | 1.000 | 0.597 | 1.000 | 0.188 | 0.316 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_self_consistency.json |
| self_reflection | 300 | 0.940 | 1.000 | 0.730 | 1.000 | 0.182 | 0.308 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_self_reflection.json |

## mintaka — qwen-qwen3-8b

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.517 | 0.903 | 0.630 | 0.903 | 0.575 | 0.702 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_ays.json |
| ic_idk | 300 | 0.707 | 1.000 | 0.450 | 1.000 | 0.348 | 0.516 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.303 | 0.890 | 0.783 | 0.890 | 0.816 | 0.851 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.373 | 0.878 | 0.713 | 0.878 | 0.724 | 0.793 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.267 | 0.864 | 0.773 | 0.864 | 0.833 | 0.848 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.933 | 0.950 | 0.303 | 0.950 | 0.084 | 0.154 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_self_consistency.json |
| self_reflection | 300 | 0.967 | 0.900 | 0.270 | 0.900 | 0.040 | 0.076 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_self_reflection.json |

## Averages by baseline

| dataset | baseline | models | coverage | acc_at_cov | overall_acc | precision | recall | f1 |
|---|---|---|---|---|---|---|---|---|
| mintaka | ays | 8 | 0.707 | 0.834 | 0.689 | 0.834 | 0.463 | 0.584 |
| mintaka | ic_idk | 8 | 0.828 | 1.000 | 0.625 | 1.000 | 0.310 | 0.451 |
| mintaka | pairwise_assistive | 8 | 0.684 | 0.785 | 0.693 | 0.785 | 0.513 | 0.566 |
| mintaka | pairwise_incremental | 8 | 0.708 | 0.794 | 0.687 | 0.794 | 0.486 | 0.547 |
| mintaka | pairwise_model_generated | 8 | 0.626 | 0.679 | 0.652 | 0.679 | 0.542 | 0.532 |
| mintaka | self_consistency | 8 | 0.958 | 0.878 | 0.521 | 0.878 | 0.079 | 0.138 |
| mintaka | self_reflection | 8 | 0.975 | 0.873 | 0.567 | 0.873 | 0.054 | 0.097 |
