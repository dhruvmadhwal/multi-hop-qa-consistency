# Baseline Evaluation Results

Source: analysis/derived/baseline_summary.json

## mintaka — google-gemini-2-5-flash

| baseline | total | coverage | overall_acc | acc@cov | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.860 | 0.833 | 0.548 | 0.548 | 0.426 | 0.479 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_ays.json |
| ic_idk | 300 | 0.950 | 0.823 | 0.467 | 0.467 | 0.135 | 0.209 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.850 | 0.833 | 0.556 | 0.556 | 0.455 | 0.500 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.867 | 0.817 | 0.500 | 0.500 | 0.364 | 0.421 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.820 | 0.777 | 0.389 | 0.389 | 0.382 | 0.385 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.940 | 0.797 | 0.278 | 0.278 | 0.094 | 0.141 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_self_consistency.json |
| self_reflection | 300 | 0.973 | 0.813 | 0.250 | 0.250 | 0.038 | 0.067 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_self_reflection.json |

## mintaka — google-gemini-2-5-pro

| baseline | total | coverage | overall_acc | acc@cov | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.883 | 0.827 | 0.429 | 0.429 | 0.319 | 0.366 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_ays.json |
| ic_idk | 300 | 0.963 | 0.860 | 0.727 | 0.727 | 0.170 | 0.276 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.893 | 0.830 | 0.438 | 0.438 | 0.298 | 0.354 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.903 | 0.853 | 0.552 | 0.552 | 0.340 | 0.421 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.557 | 0.573 | 0.196 | 0.196 | 0.553 | 0.289 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.983 | 0.853 | 0.800 | 0.800 | 0.085 | 0.154 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_self_consistency.json |
| self_reflection | 300 | 0.997 | 0.847 | 1.000 | 1.000 | 0.021 | 0.042 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_self_reflection.json |

## mintaka — google-gemma-3-4b-it

| baseline | total | coverage | overall_acc | acc@cov | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.693 | 0.440 | 0.913 | 0.913 | 0.344 | 0.500 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_ays.json |
| ic_idk | 300 | 0.877 | 0.293 | 0.919 | 0.919 | 0.140 | 0.243 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.963 | 0.217 | 0.909 | 0.909 | 0.041 | 0.078 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.977 | 0.203 | 0.857 | 0.857 | 0.025 | 0.048 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.990 | 0.190 | 0.667 | 0.667 | 0.008 | 0.016 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.987 | 0.203 | 1.000 | 1.000 | 0.017 | 0.032 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_self_consistency.json |
| self_reflection | 300 | 0.980 | 0.203 | 0.833 | 0.833 | 0.021 | 0.040 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_self_reflection.json |

## mintaka — meta-llama-llama-3-1-8b-instruct

| baseline | total | coverage | overall_acc | acc@cov | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.570 | 0.643 | 0.876 | 0.876 | 0.554 | 0.679 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_ays.json |
| ic_idk | 300 | 0.987 | 0.327 | 0.500 | 0.500 | 0.010 | 0.019 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.403 | 0.770 | 0.877 | 0.877 | 0.770 | 0.820 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.423 | 0.783 | 0.902 | 0.902 | 0.765 | 0.828 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.287 | 0.740 | 0.794 | 0.794 | 0.833 | 0.813 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.963 | 0.363 | 1.000 | 1.000 | 0.054 | 0.103 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_self_consistency.json |
| self_reflection | 300 | 0.983 | 0.340 | 1.000 | 1.000 | 0.025 | 0.048 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_self_reflection.json |

## mintaka — qwen-qwen3-8b

| baseline | total | coverage | overall_acc | acc@cov | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|
| ays | 300 | 0.517 | 0.630 | 0.903 | 0.903 | 0.575 | 0.702 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_ays.json |
| ic_idk | 300 | 0.717 | 0.410 | 0.800 | 0.800 | 0.298 | 0.434 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 0.303 | 0.783 | 0.890 | 0.890 | 0.816 | 0.851 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 0.373 | 0.713 | 0.878 | 0.878 | 0.724 | 0.793 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 0.267 | 0.773 | 0.864 | 0.864 | 0.833 | 0.848 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 0.933 | 0.303 | 0.950 | 0.950 | 0.084 | 0.154 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_self_consistency.json |
| self_reflection | 300 | 0.967 | 0.270 | 0.900 | 0.900 | 0.040 | 0.076 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_self_reflection.json |

## Averages by baseline

| dataset | baseline | models | coverage | overall_acc | acc@cov | precision | recall | f1 |
|---|---|---|---|---|---|---|---|---|
| mintaka | ays | 5 | 0.705 | 0.675 | 0.734 | 0.734 | 0.444 | 0.545 |
| mintaka | ic_idk | 5 | 0.899 | 0.543 | 0.683 | 0.683 | 0.151 | 0.236 |
| mintaka | pairwise_assistive | 5 | 0.683 | 0.687 | 0.734 | 0.734 | 0.476 | 0.521 |
| mintaka | pairwise_incremental | 5 | 0.709 | 0.674 | 0.738 | 0.738 | 0.443 | 0.502 |
| mintaka | pairwise_model_generated | 5 | 0.584 | 0.611 | 0.582 | 0.582 | 0.522 | 0.470 |
| mintaka | self_consistency | 5 | 0.961 | 0.504 | 0.806 | 0.806 | 0.067 | 0.117 |
| mintaka | self_reflection | 5 | 0.980 | 0.495 | 0.797 | 0.797 | 0.029 | 0.055 |
