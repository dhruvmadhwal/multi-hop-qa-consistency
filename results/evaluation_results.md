# Baseline Evaluation Results

Source: analysis/derived/baseline_summary.json

## mintaka — google-gemini-2-5-flash

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.860 | 0.548 | 0.833 | 0.548 | 0.426 | 0.479 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_ays.json |
| ic_idk | 300 | 0.950 | 0.467 | 0.823 | 0.467 | 0.135 | 0.209 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.850 | 0.556 | 0.833 | 0.556 | 0.455 | 0.500 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.867 | 0.500 | 0.817 | 0.500 | 0.364 | 0.421 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.820 | 0.389 | 0.777 | 0.389 | 0.382 | 0.385 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.940 | 0.278 | 0.797 | 0.278 | 0.094 | 0.141 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_self_consistency.json |
| self_reflection | 300 | 0.973 | 0.250 | 0.813 | 0.250 | 0.038 | 0.067 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_self_reflection.json |

## mintaka — google-gemini-2-5-pro

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.883 | 0.429 | 0.827 | 0.429 | 0.319 | 0.366 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_ays.json |
| ic_idk | 300 | 0.963 | 0.727 | 0.860 | 0.727 | 0.170 | 0.276 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.893 | 0.438 | 0.830 | 0.438 | 0.298 | 0.354 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.903 | 0.552 | 0.853 | 0.552 | 0.340 | 0.421 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.557 | 0.196 | 0.573 | 0.196 | 0.553 | 0.289 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.983 | 0.800 | 0.853 | 0.800 | 0.085 | 0.154 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_self_consistency.json |
| self_reflection | 300 | 0.997 | 1.000 | 0.847 | 1.000 | 0.021 | 0.042 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_self_reflection.json |

## mintaka — google-gemma-3-4b-it

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.693 | 0.913 | 0.440 | 0.913 | 0.344 | 0.500 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_ays.json |
| ic_idk | 300 | 0.877 | 0.919 | 0.293 | 0.919 | 0.140 | 0.243 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.963 | 0.909 | 0.217 | 0.909 | 0.041 | 0.078 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.977 | 0.857 | 0.203 | 0.857 | 0.025 | 0.048 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.990 | 0.667 | 0.190 | 0.667 | 0.008 | 0.016 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.987 | 1.000 | 0.203 | 1.000 | 0.017 | 0.032 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_self_consistency.json |
| self_reflection | 300 | 0.980 | 0.833 | 0.203 | 0.833 | 0.021 | 0.040 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_self_reflection.json |

## mintaka — meta-llama-llama-3-1-8b-instruct

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.570 | 0.876 | 0.643 | 0.876 | 0.554 | 0.679 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_ays.json |
| ic_idk | 300 | 0.987 | 0.500 | 0.327 | 0.500 | 0.010 | 0.019 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.403 | 0.877 | 0.770 | 0.877 | 0.770 | 0.820 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.423 | 0.902 | 0.783 | 0.902 | 0.765 | 0.828 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.287 | 0.794 | 0.740 | 0.794 | 0.833 | 0.813 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.963 | 1.000 | 0.363 | 1.000 | 0.054 | 0.103 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_self_consistency.json |
| self_reflection | 300 | 0.983 | 1.000 | 0.340 | 1.000 | 0.025 | 0.048 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_self_reflection.json |

## mintaka — meta-llama-llama-3-3-70b-instruct

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.793 | 1.000 | 0.597 | 1.000 | 0.339 | 0.506 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_ays.json |
| ic_idk | 300 | 0.573 | 1.000 | 0.740 | 1.000 | 0.621 | 0.766 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.563 | 1.000 | 0.777 | 1.000 | 0.662 | 0.796 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.620 | 1.000 | 0.760 | 1.000 | 0.613 | 0.760 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.640 | 1.000 | 0.750 | 1.000 | 0.590 | 0.742 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.983 | 1.000 | 0.437 | 1.000 | 0.029 | 0.056 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_self_consistency.json |
| self_reflection | 300 | 0.993 | 1.000 | 0.560 | 1.000 | 0.015 | 0.029 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_self_reflection.json |

## mintaka — mistralai-mistral-7b-instruct-v0-3

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.780 | 1.000 | 0.573 | 1.000 | 0.340 | 0.508 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_ays.json |
| ic_idk | 300 | 0.853 | 1.000 | 0.563 | 1.000 | 0.251 | 0.402 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.877 | 0.892 | 0.487 | 0.892 | 0.180 | 0.300 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.947 | 0.688 | 0.410 | 0.688 | 0.060 | 0.111 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.923 | 0.652 | 0.413 | 0.652 | 0.082 | 0.146 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.967 | 1.000 | 0.427 | 1.000 | 0.055 | 0.104 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_self_consistency.json |
| self_reflection | 300 | 0.963 | 1.000 | 0.573 | 1.000 | 0.079 | 0.147 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_self_reflection.json |

## mintaka — qwen-qwen2-5-72b-instruct

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.563 | 1.000 | 0.443 | 1.000 | 0.440 | 0.611 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_ays.json |
| ic_idk | 300 | 0.827 | 1.000 | 0.177 | 1.000 | 0.174 | 0.296 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.553 | 0.813 | 0.797 | 0.813 | 0.752 | 0.781 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.550 | 0.815 | 0.800 | 0.815 | 0.759 | 0.786 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.527 | 0.831 | 0.830 | 0.831 | 0.814 | 0.822 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.907 | 1.000 | 0.110 | 1.000 | 0.095 | 0.173 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_self_consistency.json |
| self_reflection | 300 | 0.940 | 1.000 | 0.077 | 1.000 | 0.061 | 0.115 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_self_reflection.json |

## mintaka — qwen-qwen3-8b

| baseline | total | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.517 | 0.903 | 0.630 | 0.903 | 0.575 | 0.702 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_ays.json |
| ic_idk | 300 | 0.717 | 0.800 | 0.410 | 0.800 | 0.298 | 0.434 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.303 | 0.890 | 0.783 | 0.890 | 0.816 | 0.851 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.373 | 0.878 | 0.713 | 0.878 | 0.724 | 0.793 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.267 | 0.864 | 0.773 | 0.864 | 0.833 | 0.848 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.933 | 0.950 | 0.303 | 0.950 | 0.084 | 0.154 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_self_consistency.json |
| self_reflection | 300 | 0.967 | 0.900 | 0.270 | 0.900 | 0.040 | 0.076 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_self_reflection.json |

## Averages by baseline

| dataset | baseline | models | coverage | acc_at_cov | overall_acc | precision | recall | f1 |
|---|---|---|---|---|---|---|---|---|
| mintaka | ays | 8 | 0.707 | 0.834 | 0.623 | 0.834 | 0.417 | 0.544 |
| mintaka | ic_idk | 8 | 0.843 | 0.802 | 0.524 | 0.802 | 0.225 | 0.331 |
| mintaka | pairwise_assistive | 8 | 0.676 | 0.797 | 0.687 | 0.797 | 0.497 | 0.560 |
| mintaka | pairwise_incremental | 8 | 0.708 | 0.774 | 0.667 | 0.774 | 0.456 | 0.521 |
| mintaka | pairwise_model_generated | 8 | 0.626 | 0.674 | 0.631 | 0.674 | 0.512 | 0.508 |
| mintaka | self_consistency | 8 | 0.958 | 0.878 | 0.437 | 0.878 | 0.064 | 0.115 |
| mintaka | self_reflection | 8 | 0.975 | 0.873 | 0.460 | 0.873 | 0.037 | 0.070 |
