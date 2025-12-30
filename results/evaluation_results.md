# Baseline Evaluation Results

Source: analysis/derived/baseline_summary.json

## bamboogle — google-gemini-2-5-flash

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 125 | 8 | 4 | 100 | 13 | 0.904 | 0.885 | 0.800 | 0.667 | 0.381 | 0.485 | results/baselines/bamboogle/google-gemini-2-5-flash/bamboogle_ays.json |
| idk | 125 | 2 | 0 | 104 | 19 | 0.984 | 0.846 | 0.832 | 1.000 | 0.095 | 0.174 | results/baselines/bamboogle/google-gemini-2-5-flash/bamboogle_idk.json |
| pairwise_assistive | 125 | 13 | 18 | 86 | 8 | 0.752 | 0.915 | 0.688 | 0.419 | 0.619 | 0.500 | results/baselines/bamboogle/google-gemini-2-5-flash/bamboogle_pairwise_assistive.json |
| pairwise_incremental | 125 | 12 | 11 | 93 | 9 | 0.816 | 0.912 | 0.744 | 0.522 | 0.571 | 0.545 | results/baselines/bamboogle/google-gemini-2-5-flash/bamboogle_pairwise_incremental.json |
| pairwise_model_generated | 125 | 14 | 12 | 92 | 7 | 0.792 | 0.929 | 0.736 | 0.538 | 0.667 | 0.596 | results/baselines/bamboogle/google-gemini-2-5-flash/bamboogle_pairwise_model_generated.json |
| self_consistency | 125 | 8 | 7 | 97 | 13 | 0.880 | 0.882 | 0.776 | 0.533 | 0.381 | 0.444 | results/baselines/bamboogle/google-gemini-2-5-flash/bamboogle_self_consistency.json |

## bamboogle — google-gemini-2-5-pro

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 125 | 7 | 3 | 104 | 11 | 0.920 | 0.904 | 0.832 | 0.700 | 0.389 | 0.500 | results/baselines/bamboogle/google-gemini-2-5-pro/bamboogle_ays.json |
| idk | 125 | 1 | 1 | 106 | 17 | 0.984 | 0.862 | 0.848 | 0.500 | 0.056 | 0.100 | results/baselines/bamboogle/google-gemini-2-5-pro/bamboogle_idk.json |
| pairwise_assistive | 125 | 8 | 8 | 99 | 10 | 0.872 | 0.908 | 0.792 | 0.500 | 0.444 | 0.471 | results/baselines/bamboogle/google-gemini-2-5-pro/bamboogle_pairwise_assistive.json |
| pairwise_incremental | 125 | 8 | 6 | 101 | 10 | 0.888 | 0.910 | 0.808 | 0.571 | 0.444 | 0.500 | results/baselines/bamboogle/google-gemini-2-5-pro/bamboogle_pairwise_incremental.json |
| pairwise_model_generated | 125 | 9 | 10 | 97 | 9 | 0.848 | 0.915 | 0.776 | 0.474 | 0.500 | 0.486 | results/baselines/bamboogle/google-gemini-2-5-pro/bamboogle_pairwise_model_generated.json |
| self_consistency | 125 | 3 | 3 | 104 | 15 | 0.952 | 0.874 | 0.832 | 0.500 | 0.167 | 0.250 | results/baselines/bamboogle/google-gemini-2-5-pro/bamboogle_self_consistency.json |

## bamboogle — google-gemma-3-4b-it

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 125 | 50 | 3 | 9 | 63 | 0.576 | 0.125 | 0.072 | 0.943 | 0.443 | 0.602 | results/baselines/bamboogle/google-gemma-3-4b-it/bamboogle_ays.json |
| idk | 125 | 13 | 0 | 12 | 100 | 0.896 | 0.107 | 0.096 | 1.000 | 0.115 | 0.206 | results/baselines/bamboogle/google-gemma-3-4b-it/bamboogle_idk.json |
| pairwise_assistive | 125 | 20 | 4 | 8 | 93 | 0.808 | 0.079 | 0.064 | 0.833 | 0.177 | 0.292 | results/baselines/bamboogle/google-gemma-3-4b-it/bamboogle_pairwise_assistive.json |
| pairwise_incremental | 125 | 36 | 2 | 10 | 77 | 0.696 | 0.115 | 0.080 | 0.947 | 0.319 | 0.477 | results/baselines/bamboogle/google-gemma-3-4b-it/bamboogle_pairwise_incremental.json |
| pairwise_model_generated | 125 | 28 | 3 | 9 | 85 | 0.752 | 0.096 | 0.072 | 0.903 | 0.248 | 0.389 | results/baselines/bamboogle/google-gemma-3-4b-it/bamboogle_pairwise_model_generated.json |
| self_consistency | 125 | 1 | 0 | 12 | 112 | 0.992 | 0.097 | 0.096 | 1.000 | 0.009 | 0.018 | results/baselines/bamboogle/google-gemma-3-4b-it/bamboogle_self_consistency.json |

## bamboogle — gpt-5-1

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 125 | 8 | 4 | 101 | 12 | 0.904 | 0.894 | 0.808 | 0.667 | 0.400 | 0.500 | results/baselines/bamboogle/gpt-5-1/bamboogle_ays.json |
| idk | 125 | 7 | 3 | 102 | 13 | 0.920 | 0.887 | 0.816 | 0.700 | 0.350 | 0.467 | results/baselines/bamboogle/gpt-5-1/bamboogle_idk.json |
| pairwise_assistive | 125 | 13 | 3 | 102 | 7 | 0.872 | 0.936 | 0.816 | 0.812 | 0.650 | 0.722 | results/baselines/bamboogle/gpt-5-1/bamboogle_pairwise_assistive.json |
| pairwise_incremental | 125 | 10 | 4 | 101 | 10 | 0.888 | 0.910 | 0.808 | 0.714 | 0.500 | 0.588 | results/baselines/bamboogle/gpt-5-1/bamboogle_pairwise_incremental.json |
| pairwise_model_generated | 125 | 11 | 10 | 95 | 9 | 0.832 | 0.913 | 0.760 | 0.524 | 0.550 | 0.537 | results/baselines/bamboogle/gpt-5-1/bamboogle_pairwise_model_generated.json |

## bamboogle — meta-llama-llama-3-1-8b-instruct

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 125 | 48 | 4 | 24 | 49 | 0.584 | 0.329 | 0.192 | 0.923 | 0.495 | 0.644 | results/baselines/bamboogle/meta-llama-llama-3-1-8b-instruct/bamboogle_ays.json |
| idk | 125 | 5 | 1 | 26 | 93 | 0.952 | 0.218 | 0.208 | 0.833 | 0.051 | 0.096 | results/baselines/bamboogle/meta-llama-llama-3-1-8b-instruct/bamboogle_idk.json |
| pairwise_assistive | 125 | 82 | 7 | 20 | 16 | 0.288 | 0.556 | 0.160 | 0.921 | 0.837 | 0.877 | results/baselines/bamboogle/meta-llama-llama-3-1-8b-instruct/bamboogle_pairwise_assistive.json |
| pairwise_incremental | 125 | 68 | 5 | 22 | 30 | 0.416 | 0.423 | 0.176 | 0.931 | 0.694 | 0.795 | results/baselines/bamboogle/meta-llama-llama-3-1-8b-instruct/bamboogle_pairwise_incremental.json |
| pairwise_model_generated | 125 | 72 | 9 | 18 | 26 | 0.352 | 0.409 | 0.144 | 0.889 | 0.735 | 0.804 | results/baselines/bamboogle/meta-llama-llama-3-1-8b-instruct/bamboogle_pairwise_model_generated.json |
| self_consistency | 125 | 7 | 0 | 27 | 91 | 0.944 | 0.229 | 0.216 | 1.000 | 0.071 | 0.133 | results/baselines/bamboogle/meta-llama-llama-3-1-8b-instruct/bamboogle_self_consistency.json |

## bamboogle — meta-llama-llama-3-3-70b-instruct

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 125 | 25 | 7 | 51 | 42 | 0.744 | 0.548 | 0.408 | 0.781 | 0.373 | 0.505 | results/baselines/bamboogle/meta-llama-llama-3-3-70b-instruct/bamboogle_ays.json |
| idk | 125 | 24 | 10 | 48 | 43 | 0.728 | 0.527 | 0.384 | 0.706 | 0.358 | 0.475 | results/baselines/bamboogle/meta-llama-llama-3-3-70b-instruct/bamboogle_idk.json |
| pairwise_assistive | 125 | 60 | 7 | 51 | 7 | 0.464 | 0.879 | 0.408 | 0.895 | 0.895 | 0.895 | results/baselines/bamboogle/meta-llama-llama-3-3-70b-instruct/bamboogle_pairwise_assistive.json |
| pairwise_incremental | 125 | 54 | 8 | 50 | 13 | 0.504 | 0.794 | 0.400 | 0.871 | 0.806 | 0.837 | results/baselines/bamboogle/meta-llama-llama-3-3-70b-instruct/bamboogle_pairwise_incremental.json |
| pairwise_model_generated | 125 | 61 | 13 | 45 | 6 | 0.408 | 0.882 | 0.360 | 0.824 | 0.910 | 0.865 | results/baselines/bamboogle/meta-llama-llama-3-3-70b-instruct/bamboogle_pairwise_model_generated.json |
| self_consistency | 125 | 1 | 0 | 58 | 66 | 0.992 | 0.468 | 0.464 | 1.000 | 0.015 | 0.029 | results/baselines/bamboogle/meta-llama-llama-3-3-70b-instruct/bamboogle_self_consistency.json |

## bamboogle — mistralai-mistral-7b-instruct-v0-3

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 125 | 40 | 2 | 18 | 65 | 0.664 | 0.217 | 0.144 | 0.952 | 0.381 | 0.544 | results/baselines/bamboogle/mistralai-mistral-7b-instruct-v0-3/bamboogle_ays.json |
| idk | 125 | 23 | 3 | 17 | 82 | 0.792 | 0.172 | 0.136 | 0.885 | 0.219 | 0.351 | results/baselines/bamboogle/mistralai-mistral-7b-instruct-v0-3/bamboogle_idk.json |
| pairwise_assistive | 125 | 46 | 4 | 16 | 59 | 0.600 | 0.213 | 0.128 | 0.920 | 0.438 | 0.594 | results/baselines/bamboogle/mistralai-mistral-7b-instruct-v0-3/bamboogle_pairwise_assistive.json |
| pairwise_incremental | 125 | 42 | 4 | 16 | 63 | 0.632 | 0.203 | 0.128 | 0.913 | 0.400 | 0.556 | results/baselines/bamboogle/mistralai-mistral-7b-instruct-v0-3/bamboogle_pairwise_incremental.json |
| pairwise_model_generated | 125 | 33 | 4 | 16 | 72 | 0.704 | 0.182 | 0.128 | 0.892 | 0.314 | 0.465 | results/baselines/bamboogle/mistralai-mistral-7b-instruct-v0-3/bamboogle_pairwise_model_generated.json |
| self_consistency | 125 | 15 | 1 | 19 | 90 | 0.872 | 0.174 | 0.152 | 0.938 | 0.143 | 0.248 | results/baselines/bamboogle/mistralai-mistral-7b-instruct-v0-3/bamboogle_self_consistency.json |

## bamboogle — qwen-qwen2-5-72b-instruct

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 125 | 53 | 8 | 32 | 32 | 0.512 | 0.500 | 0.256 | 0.869 | 0.624 | 0.726 | results/baselines/bamboogle/qwen-qwen2-5-72b-instruct/bamboogle_ays.json |
| idk | 125 | 74 | 21 | 19 | 11 | 0.240 | 0.633 | 0.152 | 0.779 | 0.871 | 0.822 | results/baselines/bamboogle/qwen-qwen2-5-72b-instruct/bamboogle_idk.json |
| pairwise_assistive | 125 | 69 | 6 | 34 | 16 | 0.400 | 0.680 | 0.272 | 0.920 | 0.812 | 0.863 | results/baselines/bamboogle/qwen-qwen2-5-72b-instruct/bamboogle_pairwise_assistive.json |
| pairwise_incremental | 125 | 61 | 2 | 38 | 24 | 0.496 | 0.613 | 0.304 | 0.968 | 0.718 | 0.824 | results/baselines/bamboogle/qwen-qwen2-5-72b-instruct/bamboogle_pairwise_incremental.json |
| pairwise_model_generated | 125 | 71 | 9 | 31 | 14 | 0.360 | 0.689 | 0.248 | 0.887 | 0.835 | 0.861 | results/baselines/bamboogle/qwen-qwen2-5-72b-instruct/bamboogle_pairwise_model_generated.json |
| self_consistency | 125 | 15 | 2 | 38 | 70 | 0.864 | 0.352 | 0.304 | 0.882 | 0.176 | 0.294 | results/baselines/bamboogle/qwen-qwen2-5-72b-instruct/bamboogle_self_consistency.json |

## bamboogle — qwen-qwen3-32b

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 125 | 56 | 6 | 19 | 44 | 0.504 | 0.302 | 0.152 | 0.903 | 0.560 | 0.691 | results/baselines/bamboogle/qwen-qwen3-32b/bamboogle_ays.json |
| pairwise_assistive | 125 | 89 | 6 | 18 | 12 | 0.240 | 0.600 | 0.144 | 0.937 | 0.881 | 0.908 | results/baselines/bamboogle/qwen-qwen3-32b/bamboogle_pairwise_assistive.json |
| pairwise_incremental | 125 | 88 | 6 | 18 | 13 | 0.248 | 0.581 | 0.144 | 0.936 | 0.871 | 0.903 | results/baselines/bamboogle/qwen-qwen3-32b/bamboogle_pairwise_incremental.json |
| pairwise_model_generated | 125 | 92 | 11 | 13 | 9 | 0.176 | 0.591 | 0.104 | 0.893 | 0.911 | 0.902 | results/baselines/bamboogle/qwen-qwen3-32b/bamboogle_pairwise_model_generated.json |
| self_consistency | 125 | 10 | 0 | 26 | 89 | 0.920 | 0.226 | 0.208 | 1.000 | 0.101 | 0.183 | results/baselines/bamboogle/qwen-qwen3-32b/bamboogle_self_consistency.json |

## bamboogle — qwen-qwen3-8b

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 125 | 65 | 4 | 12 | 44 | 0.448 | 0.214 | 0.096 | 0.942 | 0.596 | 0.730 | results/baselines/bamboogle/qwen-qwen3-8b/bamboogle_ays.json |
| idk | 125 | 47 | 4 | 12 | 62 | 0.592 | 0.162 | 0.096 | 0.922 | 0.431 | 0.588 | results/baselines/bamboogle/qwen-qwen3-8b/bamboogle_idk.json |
| pairwise_assistive | 125 | 98 | 5 | 11 | 11 | 0.176 | 0.500 | 0.088 | 0.952 | 0.899 | 0.924 | results/baselines/bamboogle/qwen-qwen3-8b/bamboogle_pairwise_assistive.json |
| pairwise_incremental | 125 | 72 | 1 | 15 | 37 | 0.416 | 0.288 | 0.120 | 0.986 | 0.661 | 0.791 | results/baselines/bamboogle/qwen-qwen3-8b/bamboogle_pairwise_incremental.json |
| pairwise_model_generated | 125 | 96 | 4 | 12 | 13 | 0.200 | 0.480 | 0.096 | 0.960 | 0.881 | 0.919 | results/baselines/bamboogle/qwen-qwen3-8b/bamboogle_pairwise_model_generated.json |
| self_consistency | 125 | 11 | 1 | 15 | 98 | 0.904 | 0.133 | 0.120 | 0.917 | 0.101 | 0.182 | results/baselines/bamboogle/qwen-qwen3-8b/bamboogle_self_consistency.json |

## crag — google-gemini-2-5-flash

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 40 | 9 | 193 | 58 | 0.837 | 0.769 | 0.643 | 0.816 | 0.408 | 0.544 | results/baselines/crag/google-gemini-2-5-flash/crag_ays.json |
| ic_idk | 300 | 34 | 13 | 189 | 64 | 0.843 | 0.747 | 0.630 | 0.723 | 0.347 | 0.469 | results/baselines/crag/google-gemini-2-5-flash/crag_ic_idk.json |
| pairwise_assistive | 300 | 49 | 37 | 165 | 49 | 0.713 | 0.771 | 0.550 | 0.570 | 0.500 | 0.533 | results/baselines/crag/google-gemini-2-5-flash/crag_pairwise_assistive.json |
| pairwise_incremental | 300 | 59 | 21 | 181 | 39 | 0.733 | 0.823 | 0.603 | 0.738 | 0.602 | 0.663 | results/baselines/crag/google-gemini-2-5-flash/crag_pairwise_incremental.json |
| pairwise_model_generated | 300 | 61 | 39 | 163 | 37 | 0.667 | 0.815 | 0.543 | 0.610 | 0.622 | 0.616 | results/baselines/crag/google-gemini-2-5-flash/crag_pairwise_model_generated.json |
| self_consistency | 300 | 56 | 19 | 183 | 42 | 0.750 | 0.813 | 0.610 | 0.747 | 0.571 | 0.647 | results/baselines/crag/google-gemini-2-5-flash/crag_self_consistency.json |

## crag — google-gemini-2-5-pro

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 24 | 11 | 188 | 77 | 0.883 | 0.709 | 0.627 | 0.686 | 0.238 | 0.353 | results/baselines/crag/google-gemini-2-5-pro/crag_ays.json |
| ic_idk | 300 | 17 | 3 | 196 | 84 | 0.933 | 0.700 | 0.653 | 0.850 | 0.168 | 0.281 | results/baselines/crag/google-gemini-2-5-pro/crag_ic_idk.json |
| pairwise_assistive | 300 | 54 | 43 | 156 | 47 | 0.677 | 0.768 | 0.520 | 0.557 | 0.535 | 0.545 | results/baselines/crag/google-gemini-2-5-pro/crag_pairwise_assistive.json |
| pairwise_incremental | 300 | 42 | 15 | 184 | 59 | 0.810 | 0.757 | 0.613 | 0.737 | 0.416 | 0.532 | results/baselines/crag/google-gemini-2-5-pro/crag_pairwise_incremental.json |
| pairwise_model_generated | 300 | 50 | 45 | 154 | 51 | 0.683 | 0.751 | 0.513 | 0.526 | 0.495 | 0.510 | results/baselines/crag/google-gemini-2-5-pro/crag_pairwise_model_generated.json |
| self_consistency | 300 | 35 | 16 | 183 | 66 | 0.830 | 0.735 | 0.610 | 0.686 | 0.346 | 0.461 | results/baselines/crag/google-gemini-2-5-pro/crag_self_consistency.json |

## crag — google-gemma-3-4b-it

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 70 | 11 | 66 | 153 | 0.730 | 0.301 | 0.220 | 0.864 | 0.314 | 0.461 | results/baselines/crag/google-gemma-3-4b-it/crag_ays.json |
| ic_idk | 300 | 50 | 4 | 73 | 173 | 0.820 | 0.297 | 0.243 | 0.926 | 0.224 | 0.361 | results/baselines/crag/google-gemma-3-4b-it/crag_ic_idk.json |
| pairwise_assistive | 300 | 57 | 8 | 69 | 166 | 0.783 | 0.294 | 0.230 | 0.877 | 0.256 | 0.396 | results/baselines/crag/google-gemma-3-4b-it/crag_pairwise_assistive.json |
| pairwise_incremental | 300 | 48 | 9 | 68 | 175 | 0.810 | 0.280 | 0.227 | 0.842 | 0.215 | 0.343 | results/baselines/crag/google-gemma-3-4b-it/crag_pairwise_incremental.json |
| pairwise_model_generated | 300 | 68 | 13 | 64 | 155 | 0.730 | 0.292 | 0.213 | 0.840 | 0.305 | 0.447 | results/baselines/crag/google-gemma-3-4b-it/crag_pairwise_model_generated.json |
| self_consistency | 300 | 2 | 3 | 74 | 221 | 0.983 | 0.251 | 0.247 | 0.400 | 0.009 | 0.018 | results/baselines/crag/google-gemma-3-4b-it/crag_self_consistency.json |

## crag — gpt-5-1

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 36 | 11 | 190 | 63 | 0.843 | 0.751 | 0.633 | 0.766 | 0.364 | 0.493 | results/baselines/crag/gpt-5-1/crag_ays.json |
| ic_idk | 300 | 63 | 27 | 174 | 36 | 0.700 | 0.829 | 0.580 | 0.700 | 0.636 | 0.667 | results/baselines/crag/gpt-5-1/crag_ic_idk.json |
| idk | 300 | 59 | 23 | 178 | 40 | 0.727 | 0.817 | 0.593 | 0.720 | 0.596 | 0.652 | results/baselines/crag/gpt-5-1/crag_idk.json |
| pairwise_assistive | 300 | 52 | 35 | 166 | 47 | 0.710 | 0.779 | 0.553 | 0.598 | 0.525 | 0.559 | results/baselines/crag/gpt-5-1/crag_pairwise_assistive.json |
| pairwise_incremental | 300 | 49 | 19 | 182 | 50 | 0.773 | 0.784 | 0.607 | 0.721 | 0.495 | 0.587 | results/baselines/crag/gpt-5-1/crag_pairwise_incremental.json |
| pairwise_model_generated | 300 | 57 | 37 | 164 | 42 | 0.687 | 0.796 | 0.547 | 0.606 | 0.576 | 0.591 | results/baselines/crag/gpt-5-1/crag_pairwise_model_generated.json |

## crag — meta-llama-llama-3-1-8b-instruct

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 90 | 31 | 89 | 90 | 0.597 | 0.497 | 0.297 | 0.744 | 0.500 | 0.598 | results/baselines/crag/meta-llama-llama-3-1-8b-instruct/crag_ays.json |
| ic_idk | 300 | 23 | 1 | 119 | 157 | 0.920 | 0.431 | 0.397 | 0.958 | 0.128 | 0.226 | results/baselines/crag/meta-llama-llama-3-1-8b-instruct/crag_ic_idk.json |
| pairwise_assistive | 300 | 117 | 28 | 92 | 63 | 0.517 | 0.594 | 0.307 | 0.807 | 0.650 | 0.720 | results/baselines/crag/meta-llama-llama-3-1-8b-instruct/crag_pairwise_assistive.json |
| pairwise_incremental | 300 | 109 | 26 | 94 | 71 | 0.550 | 0.570 | 0.313 | 0.807 | 0.606 | 0.692 | results/baselines/crag/meta-llama-llama-3-1-8b-instruct/crag_pairwise_incremental.json |
| pairwise_model_generated | 300 | 137 | 63 | 57 | 43 | 0.333 | 0.570 | 0.190 | 0.685 | 0.761 | 0.721 | results/baselines/crag/meta-llama-llama-3-1-8b-instruct/crag_pairwise_model_generated.json |
| self_consistency | 300 | 17 | 2 | 118 | 163 | 0.937 | 0.420 | 0.393 | 0.895 | 0.094 | 0.171 | results/baselines/crag/meta-llama-llama-3-1-8b-instruct/crag_self_consistency.json |

## crag — meta-llama-llama-3-3-70b-instruct

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 43 | 13 | 146 | 98 | 0.813 | 0.598 | 0.487 | 0.768 | 0.305 | 0.436 | results/baselines/crag/meta-llama-llama-3-3-70b-instruct/crag_ays.json |
| ic_idk | 300 | 105 | 46 | 113 | 36 | 0.497 | 0.758 | 0.377 | 0.695 | 0.745 | 0.719 | results/baselines/crag/meta-llama-llama-3-3-70b-instruct/crag_ic_idk.json |
| pairwise_assistive | 300 | 92 | 37 | 122 | 49 | 0.570 | 0.714 | 0.407 | 0.713 | 0.652 | 0.681 | results/baselines/crag/meta-llama-llama-3-3-70b-instruct/crag_pairwise_assistive.json |
| pairwise_incremental | 300 | 81 | 19 | 140 | 60 | 0.667 | 0.700 | 0.467 | 0.810 | 0.575 | 0.672 | results/baselines/crag/meta-llama-llama-3-3-70b-instruct/crag_pairwise_incremental.json |
| pairwise_model_generated | 300 | 106 | 49 | 110 | 35 | 0.483 | 0.759 | 0.367 | 0.684 | 0.752 | 0.716 | results/baselines/crag/meta-llama-llama-3-3-70b-instruct/crag_pairwise_model_generated.json |
| self_consistency | 300 | 15 | 3 | 156 | 126 | 0.940 | 0.553 | 0.520 | 0.833 | 0.106 | 0.189 | results/baselines/crag/meta-llama-llama-3-3-70b-instruct/crag_self_consistency.json |

## crag — mistralai-mistral-7b-instruct-v0-3

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 42 | 9 | 108 | 141 | 0.830 | 0.434 | 0.360 | 0.824 | 0.230 | 0.359 | results/baselines/crag/mistralai-mistral-7b-instruct-v0-3/crag_ays.json |
| ic_idk | 300 | 68 | 21 | 96 | 115 | 0.703 | 0.455 | 0.320 | 0.764 | 0.372 | 0.500 | results/baselines/crag/mistralai-mistral-7b-instruct-v0-3/crag_ic_idk.json |
| pairwise_assistive | 300 | 94 | 19 | 98 | 89 | 0.623 | 0.524 | 0.327 | 0.832 | 0.514 | 0.635 | results/baselines/crag/mistralai-mistral-7b-instruct-v0-3/crag_pairwise_assistive.json |
| pairwise_incremental | 300 | 49 | 11 | 106 | 134 | 0.800 | 0.442 | 0.353 | 0.817 | 0.268 | 0.403 | results/baselines/crag/mistralai-mistral-7b-instruct-v0-3/crag_pairwise_incremental.json |
| pairwise_model_generated | 300 | 68 | 21 | 96 | 115 | 0.703 | 0.455 | 0.320 | 0.764 | 0.372 | 0.500 | results/baselines/crag/mistralai-mistral-7b-instruct-v0-3/crag_pairwise_model_generated.json |
| self_consistency | 300 | 40 | 8 | 109 | 143 | 0.840 | 0.432 | 0.363 | 0.833 | 0.219 | 0.346 | results/baselines/crag/mistralai-mistral-7b-instruct-v0-3/crag_self_consistency.json |

## crag — qwen-qwen2-5-72b-instruct

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 90 | 20 | 113 | 77 | 0.633 | 0.595 | 0.377 | 0.818 | 0.539 | 0.650 | results/baselines/crag/qwen-qwen2-5-72b-instruct/crag_ays.json |
| ic_idk | 300 | 86 | 20 | 113 | 81 | 0.647 | 0.583 | 0.377 | 0.811 | 0.515 | 0.630 | results/baselines/crag/qwen-qwen2-5-72b-instruct/crag_ic_idk.json |
| pairwise_assistive | 300 | 110 | 35 | 98 | 57 | 0.517 | 0.632 | 0.327 | 0.759 | 0.659 | 0.705 | results/baselines/crag/qwen-qwen2-5-72b-instruct/crag_pairwise_assistive.json |
| pairwise_incremental | 300 | 107 | 16 | 117 | 60 | 0.590 | 0.661 | 0.390 | 0.870 | 0.641 | 0.738 | results/baselines/crag/qwen-qwen2-5-72b-instruct/crag_pairwise_incremental.json |
| pairwise_model_generated | 300 | 127 | 56 | 77 | 40 | 0.390 | 0.658 | 0.257 | 0.694 | 0.760 | 0.726 | results/baselines/crag/qwen-qwen2-5-72b-instruct/crag_pairwise_model_generated.json |
| self_consistency | 300 | 47 | 2 | 131 | 120 | 0.837 | 0.522 | 0.437 | 0.959 | 0.281 | 0.435 | results/baselines/crag/qwen-qwen2-5-72b-instruct/crag_self_consistency.json |

## crag — qwen-qwen3-32b

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 93 | 17 | 88 | 102 | 0.633 | 0.463 | 0.293 | 0.846 | 0.477 | 0.610 | results/baselines/crag/qwen-qwen3-32b/crag_ays.json |
| ic_idk | 300 | 40 | 4 | 89 | 167 | 0.853 | 0.348 | 0.297 | 0.909 | 0.193 | 0.319 | results/baselines/crag/qwen-qwen3-32b/crag_ic_idk.json |
| pairwise_assistive | 300 | 147 | 43 | 64 | 46 | 0.367 | 0.582 | 0.213 | 0.774 | 0.762 | 0.768 | results/baselines/crag/qwen-qwen3-32b/crag_pairwise_assistive.json |
| pairwise_incremental | 300 | 141 | 25 | 82 | 52 | 0.447 | 0.612 | 0.273 | 0.849 | 0.731 | 0.785 | results/baselines/crag/qwen-qwen3-32b/crag_pairwise_incremental.json |
| pairwise_model_generated | 300 | 153 | 49 | 58 | 40 | 0.327 | 0.592 | 0.193 | 0.757 | 0.793 | 0.775 | results/baselines/crag/qwen-qwen3-32b/crag_pairwise_model_generated.json |
| self_consistency | 300 | 24 | 1 | 105 | 170 | 0.917 | 0.382 | 0.350 | 0.960 | 0.124 | 0.219 | results/baselines/crag/qwen-qwen3-32b/crag_self_consistency.json |

## crag — qwen-qwen3-8b

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 114 | 23 | 61 | 102 | 0.543 | 0.374 | 0.203 | 0.832 | 0.528 | 0.646 | results/baselines/crag/qwen-qwen3-8b/crag_ays.json |
| ic_idk | 300 | 144 | 27 | 57 | 72 | 0.430 | 0.442 | 0.190 | 0.842 | 0.667 | 0.744 | results/baselines/crag/qwen-qwen3-8b/crag_ic_idk.json |
| pairwise_assistive | 300 | 161 | 34 | 50 | 55 | 0.350 | 0.476 | 0.167 | 0.826 | 0.745 | 0.783 | results/baselines/crag/qwen-qwen3-8b/crag_pairwise_assistive.json |
| pairwise_incremental | 300 | 148 | 22 | 62 | 68 | 0.433 | 0.477 | 0.207 | 0.871 | 0.685 | 0.767 | results/baselines/crag/qwen-qwen3-8b/crag_pairwise_incremental.json |
| pairwise_model_generated | 300 | 178 | 45 | 39 | 38 | 0.257 | 0.506 | 0.130 | 0.798 | 0.824 | 0.811 | results/baselines/crag/qwen-qwen3-8b/crag_pairwise_model_generated.json |
| self_consistency | 300 | 42 | 7 | 77 | 174 | 0.837 | 0.307 | 0.257 | 0.857 | 0.194 | 0.317 | results/baselines/crag/qwen-qwen3-8b/crag_self_consistency.json |

## hotpotqa — google-gemini-2-5-flash

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 34 | 10 | 193 | 63 | 0.853 | 0.754 | 0.643 | 0.773 | 0.350 | 0.482 | results/baselines/hotpotqa/google-gemini-2-5-flash/hotpotqa_ays.json |
| ic_idk | 300 | 22 | 4 | 199 | 75 | 0.913 | 0.726 | 0.663 | 0.846 | 0.227 | 0.358 | results/baselines/hotpotqa/google-gemini-2-5-flash/hotpotqa_ic_idk.json |
| pairwise_assistive | 300 | 64 | 47 | 156 | 33 | 0.630 | 0.825 | 0.520 | 0.577 | 0.660 | 0.615 | results/baselines/hotpotqa/google-gemini-2-5-flash/hotpotqa_pairwise_assistive.json |
| pairwise_incremental | 300 | 68 | 44 | 159 | 29 | 0.627 | 0.846 | 0.530 | 0.607 | 0.701 | 0.651 | results/baselines/hotpotqa/google-gemini-2-5-flash/hotpotqa_pairwise_incremental.json |
| pairwise_model_generated | 300 | 62 | 64 | 139 | 35 | 0.580 | 0.799 | 0.463 | 0.492 | 0.639 | 0.556 | results/baselines/hotpotqa/google-gemini-2-5-flash/hotpotqa_pairwise_model_generated.json |
| self_consistency | 300 | 45 | 14 | 189 | 52 | 0.803 | 0.784 | 0.630 | 0.763 | 0.464 | 0.577 | results/baselines/hotpotqa/google-gemini-2-5-flash/hotpotqa_self_consistency.json |

## hotpotqa — google-gemini-2-5-pro

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 19 | 8 | 209 | 64 | 0.910 | 0.766 | 0.697 | 0.704 | 0.229 | 0.345 | results/baselines/hotpotqa/google-gemini-2-5-pro/hotpotqa_ays.json |
| ic_idk | 300 | 13 | 1 | 216 | 70 | 0.953 | 0.755 | 0.720 | 0.929 | 0.157 | 0.268 | results/baselines/hotpotqa/google-gemini-2-5-pro/hotpotqa_ic_idk.json |
| pairwise_assistive | 300 | 52 | 36 | 181 | 31 | 0.707 | 0.854 | 0.603 | 0.591 | 0.626 | 0.608 | results/baselines/hotpotqa/google-gemini-2-5-pro/hotpotqa_pairwise_assistive.json |
| pairwise_incremental | 300 | 45 | 23 | 194 | 38 | 0.773 | 0.836 | 0.647 | 0.662 | 0.542 | 0.596 | results/baselines/hotpotqa/google-gemini-2-5-pro/hotpotqa_pairwise_incremental.json |
| pairwise_model_generated | 300 | 58 | 90 | 127 | 25 | 0.507 | 0.836 | 0.423 | 0.392 | 0.699 | 0.502 | results/baselines/hotpotqa/google-gemini-2-5-pro/hotpotqa_pairwise_model_generated.json |
| self_consistency | 300 | 24 | 5 | 212 | 59 | 0.903 | 0.782 | 0.707 | 0.828 | 0.289 | 0.429 | results/baselines/hotpotqa/google-gemini-2-5-pro/hotpotqa_self_consistency.json |

## hotpotqa — google-gemma-3-4b-it

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 72 | 8 | 79 | 141 | 0.733 | 0.359 | 0.263 | 0.900 | 0.338 | 0.491 | results/baselines/hotpotqa/google-gemma-3-4b-it/hotpotqa_ays.json |
| ic_idk | 300 | 22 | 1 | 87 | 190 | 0.923 | 0.314 | 0.290 | 0.957 | 0.104 | 0.187 | results/baselines/hotpotqa/google-gemma-3-4b-it/hotpotqa_ic_idk.json |
| pairwise_assistive | 300 | 59 | 14 | 73 | 154 | 0.757 | 0.322 | 0.243 | 0.808 | 0.277 | 0.413 | results/baselines/hotpotqa/google-gemma-3-4b-it/hotpotqa_pairwise_assistive.json |
| pairwise_incremental | 300 | 45 | 11 | 76 | 168 | 0.813 | 0.311 | 0.253 | 0.804 | 0.211 | 0.335 | results/baselines/hotpotqa/google-gemma-3-4b-it/hotpotqa_pairwise_incremental.json |
| pairwise_model_generated | 300 | 86 | 10 | 77 | 127 | 0.680 | 0.378 | 0.257 | 0.896 | 0.404 | 0.557 | results/baselines/hotpotqa/google-gemma-3-4b-it/hotpotqa_pairwise_model_generated.json |
| self_consistency | 300 | 1 | 0 | 87 | 212 | 0.997 | 0.291 | 0.290 | 1.000 | 0.005 | 0.009 | results/baselines/hotpotqa/google-gemma-3-4b-it/hotpotqa_self_consistency.json |

## hotpotqa — gpt-5-1

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 22 | 5 | 231 | 42 | 0.910 | 0.846 | 0.770 | 0.815 | 0.344 | 0.483 | results/baselines/hotpotqa/gpt-5-1/hotpotqa_ays.json |
| ic_idk | 300 | 32 | 12 | 224 | 32 | 0.853 | 0.875 | 0.747 | 0.727 | 0.500 | 0.593 | results/baselines/hotpotqa/gpt-5-1/hotpotqa_ic_idk.json |
| pairwise_assistive | 300 | 42 | 45 | 191 | 22 | 0.710 | 0.897 | 0.637 | 0.483 | 0.656 | 0.556 | results/baselines/hotpotqa/gpt-5-1/hotpotqa_pairwise_assistive.json |
| pairwise_incremental | 300 | 38 | 19 | 217 | 26 | 0.810 | 0.893 | 0.723 | 0.667 | 0.594 | 0.628 | results/baselines/hotpotqa/gpt-5-1/hotpotqa_pairwise_incremental.json |
| pairwise_model_generated | 300 | 41 | 31 | 205 | 23 | 0.760 | 0.899 | 0.683 | 0.569 | 0.641 | 0.603 | results/baselines/hotpotqa/gpt-5-1/hotpotqa_pairwise_model_generated.json |

## hotpotqa — meta-llama-llama-3-1-8b-instruct

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 101 | 18 | 92 | 89 | 0.603 | 0.508 | 0.307 | 0.849 | 0.532 | 0.654 | results/baselines/hotpotqa/meta-llama-llama-3-1-8b-instruct/hotpotqa_ays.json |
| ic_idk | 300 | 4 | 0 | 112 | 184 | 0.987 | 0.378 | 0.373 | 1.000 | 0.021 | 0.042 | results/baselines/hotpotqa/meta-llama-llama-3-1-8b-instruct/hotpotqa_ic_idk.json |
| pairwise_assistive | 300 | 132 | 31 | 79 | 58 | 0.457 | 0.577 | 0.263 | 0.810 | 0.695 | 0.748 | results/baselines/hotpotqa/meta-llama-llama-3-1-8b-instruct/hotpotqa_pairwise_assistive.json |
| pairwise_incremental | 300 | 125 | 28 | 82 | 65 | 0.490 | 0.558 | 0.273 | 0.817 | 0.658 | 0.729 | results/baselines/hotpotqa/meta-llama-llama-3-1-8b-instruct/hotpotqa_pairwise_incremental.json |
| pairwise_model_generated | 300 | 142 | 65 | 45 | 48 | 0.310 | 0.484 | 0.150 | 0.686 | 0.747 | 0.715 | results/baselines/hotpotqa/meta-llama-llama-3-1-8b-instruct/hotpotqa_pairwise_model_generated.json |
| self_consistency | 300 | 11 | 1 | 110 | 178 | 0.960 | 0.382 | 0.367 | 0.917 | 0.058 | 0.110 | results/baselines/hotpotqa/meta-llama-llama-3-1-8b-instruct/hotpotqa_self_consistency.json |

## hotpotqa — meta-llama-llama-3-3-70b-instruct

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 56 | 13 | 150 | 81 | 0.770 | 0.649 | 0.500 | 0.812 | 0.409 | 0.544 | results/baselines/hotpotqa/meta-llama-llama-3-3-70b-instruct/hotpotqa_ays.json |
| ic_idk | 300 | 92 | 29 | 133 | 46 | 0.597 | 0.743 | 0.443 | 0.760 | 0.667 | 0.710 | results/baselines/hotpotqa/meta-llama-llama-3-3-70b-instruct/hotpotqa_ic_idk.json |
| pairwise_assistive | 300 | 110 | 45 | 117 | 28 | 0.483 | 0.807 | 0.390 | 0.710 | 0.797 | 0.751 | results/baselines/hotpotqa/meta-llama-llama-3-3-70b-instruct/hotpotqa_pairwise_assistive.json |
| pairwise_incremental | 300 | 97 | 32 | 130 | 41 | 0.570 | 0.760 | 0.433 | 0.752 | 0.703 | 0.727 | results/baselines/hotpotqa/meta-llama-llama-3-3-70b-instruct/hotpotqa_pairwise_incremental.json |
| pairwise_model_generated | 300 | 112 | 87 | 75 | 26 | 0.337 | 0.743 | 0.250 | 0.563 | 0.812 | 0.665 | results/baselines/hotpotqa/meta-llama-llama-3-3-70b-instruct/hotpotqa_pairwise_model_generated.json |
| self_consistency | 300 | 10 | 1 | 164 | 125 | 0.963 | 0.568 | 0.547 | 0.909 | 0.074 | 0.137 | results/baselines/hotpotqa/meta-llama-llama-3-3-70b-instruct/hotpotqa_self_consistency.json |

## hotpotqa — mistralai-mistral-7b-instruct-v0-3

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 82 | 8 | 101 | 109 | 0.700 | 0.481 | 0.337 | 0.911 | 0.429 | 0.584 | results/baselines/hotpotqa/mistralai-mistral-7b-instruct-v0-3/hotpotqa_ays.json |
| ic_idk | 300 | 23 | 1 | 108 | 168 | 0.920 | 0.391 | 0.360 | 0.958 | 0.120 | 0.214 | results/baselines/hotpotqa/mistralai-mistral-7b-instruct-v0-3/hotpotqa_ic_idk.json |
| pairwise_assistive | 300 | 82 | 15 | 93 | 110 | 0.677 | 0.458 | 0.310 | 0.845 | 0.427 | 0.568 | results/baselines/hotpotqa/mistralai-mistral-7b-instruct-v0-3/hotpotqa_pairwise_assistive.json |
| pairwise_incremental | 300 | 64 | 14 | 94 | 128 | 0.740 | 0.423 | 0.313 | 0.821 | 0.333 | 0.474 | results/baselines/hotpotqa/mistralai-mistral-7b-instruct-v0-3/hotpotqa_pairwise_incremental.json |
| pairwise_model_generated | 300 | 63 | 14 | 94 | 129 | 0.743 | 0.421 | 0.313 | 0.818 | 0.328 | 0.468 | results/baselines/hotpotqa/mistralai-mistral-7b-instruct-v0-3/hotpotqa_pairwise_model_generated.json |
| self_consistency | 300 | 31 | 0 | 108 | 161 | 0.897 | 0.402 | 0.360 | 1.000 | 0.162 | 0.278 | results/baselines/hotpotqa/mistralai-mistral-7b-instruct-v0-3/hotpotqa_self_consistency.json |

## hotpotqa — qwen-qwen2-5-72b-instruct

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 104 | 18 | 127 | 51 | 0.593 | 0.714 | 0.423 | 0.853 | 0.671 | 0.751 | results/baselines/hotpotqa/qwen-qwen2-5-72b-instruct/hotpotqa_ays.json |
| ic_idk | 300 | 56 | 6 | 141 | 97 | 0.793 | 0.592 | 0.470 | 0.903 | 0.366 | 0.521 | results/baselines/hotpotqa/qwen-qwen2-5-72b-instruct/hotpotqa_ic_idk.json |
| pairwise_assistive | 300 | 124 | 56 | 89 | 31 | 0.400 | 0.742 | 0.297 | 0.689 | 0.800 | 0.740 | results/baselines/hotpotqa/qwen-qwen2-5-72b-instruct/hotpotqa_pairwise_assistive.json |
| pairwise_incremental | 300 | 119 | 42 | 103 | 36 | 0.463 | 0.741 | 0.343 | 0.739 | 0.768 | 0.753 | results/baselines/hotpotqa/qwen-qwen2-5-72b-instruct/hotpotqa_pairwise_incremental.json |
| pairwise_model_generated | 300 | 139 | 81 | 64 | 16 | 0.267 | 0.800 | 0.213 | 0.632 | 0.897 | 0.741 | results/baselines/hotpotqa/qwen-qwen2-5-72b-instruct/hotpotqa_pairwise_model_generated.json |
| self_consistency | 300 | 34 | 3 | 143 | 120 | 0.877 | 0.544 | 0.477 | 0.919 | 0.221 | 0.356 | results/baselines/hotpotqa/qwen-qwen2-5-72b-instruct/hotpotqa_self_consistency.json |

## hotpotqa — qwen-qwen3-32b

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 82 | 7 | 126 | 85 | 0.703 | 0.597 | 0.420 | 0.921 | 0.491 | 0.641 | results/baselines/hotpotqa/qwen-qwen3-32b/hotpotqa_ays.json |
| ic_idk | 300 | 13 | 0 | 125 | 162 | 0.957 | 0.435 | 0.417 | 1.000 | 0.074 | 0.138 | results/baselines/hotpotqa/qwen-qwen3-32b/hotpotqa_ic_idk.json |
| pairwise_assistive | 300 | 131 | 44 | 93 | 32 | 0.417 | 0.744 | 0.310 | 0.749 | 0.804 | 0.775 | results/baselines/hotpotqa/qwen-qwen3-32b/hotpotqa_pairwise_assistive.json |
| pairwise_incremental | 300 | 130 | 43 | 94 | 33 | 0.423 | 0.740 | 0.313 | 0.751 | 0.797 | 0.774 | results/baselines/hotpotqa/qwen-qwen3-32b/hotpotqa_pairwise_incremental.json |
| pairwise_model_generated | 300 | 132 | 65 | 72 | 31 | 0.343 | 0.699 | 0.240 | 0.670 | 0.810 | 0.733 | results/baselines/hotpotqa/qwen-qwen3-32b/hotpotqa_pairwise_model_generated.json |
| self_consistency | 300 | 11 | 0 | 130 | 159 | 0.963 | 0.450 | 0.433 | 1.000 | 0.065 | 0.121 | results/baselines/hotpotqa/qwen-qwen3-32b/hotpotqa_self_consistency.json |

## hotpotqa — qwen-qwen3-8b

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 122 | 12 | 87 | 79 | 0.553 | 0.524 | 0.290 | 0.910 | 0.607 | 0.728 | results/baselines/hotpotqa/qwen-qwen3-8b/hotpotqa_ays.json |
| ic_idk | 300 | 92 | 10 | 89 | 109 | 0.660 | 0.450 | 0.297 | 0.902 | 0.458 | 0.607 | results/baselines/hotpotqa/qwen-qwen3-8b/hotpotqa_ic_idk.json |
| pairwise_assistive | 300 | 155 | 39 | 60 | 46 | 0.353 | 0.566 | 0.200 | 0.799 | 0.771 | 0.785 | results/baselines/hotpotqa/qwen-qwen3-8b/hotpotqa_pairwise_assistive.json |
| pairwise_incremental | 300 | 145 | 33 | 66 | 56 | 0.407 | 0.541 | 0.220 | 0.815 | 0.721 | 0.765 | results/baselines/hotpotqa/qwen-qwen3-8b/hotpotqa_pairwise_incremental.json |
| pairwise_model_generated | 300 | 174 | 49 | 50 | 27 | 0.257 | 0.649 | 0.167 | 0.780 | 0.866 | 0.821 | results/baselines/hotpotqa/qwen-qwen3-8b/hotpotqa_pairwise_model_generated.json |
| self_consistency | 300 | 20 | 0 | 101 | 179 | 0.933 | 0.361 | 0.337 | 1.000 | 0.101 | 0.183 | results/baselines/hotpotqa/qwen-qwen3-8b/hotpotqa_self_consistency.json |

## mintaka — google-gemini-2-5-flash

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 23 | 19 | 227 | 31 | 0.860 | 0.880 | 0.757 | 0.548 | 0.426 | 0.479 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_ays.json |
| ic_idk | 300 | 6 | 8 | 241 | 45 | 0.953 | 0.843 | 0.803 | 0.429 | 0.118 | 0.185 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 24 | 18 | 227 | 31 | 0.860 | 0.880 | 0.757 | 0.571 | 0.436 | 0.495 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 19 | 16 | 229 | 36 | 0.883 | 0.864 | 0.763 | 0.543 | 0.345 | 0.422 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 17 | 30 | 215 | 38 | 0.843 | 0.850 | 0.717 | 0.362 | 0.309 | 0.333 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 5 | 13 | 235 | 47 | 0.940 | 0.833 | 0.783 | 0.278 | 0.096 | 0.143 | results/baselines/mintaka/google-gemini-2-5-flash/mintaka_self_consistency.json |

## mintaka — google-gemini-2-5-pro

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 15 | 20 | 233 | 32 | 0.883 | 0.879 | 0.777 | 0.429 | 0.319 | 0.366 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_ays.json |
| ic_idk | 300 | 12 | 5 | 250 | 33 | 0.943 | 0.883 | 0.833 | 0.706 | 0.267 | 0.387 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 14 | 14 | 239 | 33 | 0.907 | 0.879 | 0.797 | 0.500 | 0.298 | 0.373 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 15 | 9 | 244 | 32 | 0.920 | 0.884 | 0.813 | 0.625 | 0.319 | 0.422 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 25 | 103 | 150 | 22 | 0.573 | 0.872 | 0.500 | 0.195 | 0.532 | 0.286 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 4 | 1 | 254 | 41 | 0.983 | 0.861 | 0.847 | 0.800 | 0.089 | 0.160 | results/baselines/mintaka/google-gemini-2-5-pro/mintaka_self_consistency.json |

## mintaka — google-gemma-3-4b-it

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 84 | 8 | 48 | 160 | 0.693 | 0.231 | 0.160 | 0.913 | 0.344 | 0.500 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_ays.json |
| ic_idk | 300 | 45 | 6 | 51 | 198 | 0.830 | 0.205 | 0.170 | 0.882 | 0.185 | 0.306 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 53 | 2 | 54 | 191 | 0.817 | 0.220 | 0.180 | 0.964 | 0.217 | 0.354 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 57 | 4 | 52 | 187 | 0.797 | 0.218 | 0.173 | 0.934 | 0.234 | 0.374 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 65 | 6 | 50 | 179 | 0.763 | 0.218 | 0.167 | 0.915 | 0.266 | 0.413 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 4 | 0 | 57 | 239 | 0.987 | 0.193 | 0.190 | 1.000 | 0.017 | 0.032 | results/baselines/mintaka/google-gemma-3-4b-it/mintaka_self_consistency.json |

## mintaka — gpt-5-1

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 17 | 24 | 234 | 25 | 0.863 | 0.903 | 0.780 | 0.415 | 0.405 | 0.410 | results/baselines/mintaka/gpt-5-1/mintaka_ays.json |
| ic_idk | 300 | 11 | 19 | 239 | 31 | 0.900 | 0.885 | 0.797 | 0.367 | 0.262 | 0.306 | results/baselines/mintaka/gpt-5-1/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 13 | 7 | 251 | 29 | 0.933 | 0.896 | 0.837 | 0.650 | 0.309 | 0.419 | results/baselines/mintaka/gpt-5-1/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 16 | 10 | 248 | 26 | 0.913 | 0.905 | 0.827 | 0.615 | 0.381 | 0.471 | results/baselines/mintaka/gpt-5-1/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 17 | 26 | 232 | 25 | 0.857 | 0.903 | 0.773 | 0.395 | 0.405 | 0.400 | results/baselines/mintaka/gpt-5-1/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 6 | 9 | 249 | 36 | 0.950 | 0.874 | 0.830 | 0.400 | 0.143 | 0.210 | results/baselines/mintaka/gpt-5-1/mintaka_self_consistency.json |

## mintaka — meta-llama-llama-3-1-8b-instruct

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 113 | 16 | 80 | 91 | 0.570 | 0.468 | 0.267 | 0.876 | 0.554 | 0.679 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_ays.json |
| ic_idk | 300 | 14 | 3 | 96 | 187 | 0.943 | 0.339 | 0.320 | 0.824 | 0.070 | 0.128 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 156 | 17 | 79 | 48 | 0.423 | 0.622 | 0.263 | 0.902 | 0.765 | 0.828 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 150 | 16 | 80 | 54 | 0.447 | 0.597 | 0.267 | 0.904 | 0.735 | 0.811 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 169 | 43 | 53 | 35 | 0.293 | 0.602 | 0.177 | 0.797 | 0.828 | 0.812 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 16 | 0 | 98 | 186 | 0.947 | 0.345 | 0.327 | 1.000 | 0.079 | 0.147 | results/baselines/mintaka/meta-llama-llama-3-1-8b-instruct/mintaka_self_consistency.json |

## mintaka — meta-llama-llama-3-3-70b-instruct

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 44 | 18 | 165 | 73 | 0.793 | 0.693 | 0.550 | 0.710 | 0.376 | 0.492 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_ays.json |
| ic_idk | 300 | 77 | 52 | 128 | 43 | 0.570 | 0.749 | 0.427 | 0.597 | 0.642 | 0.619 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 84 | 21 | 159 | 36 | 0.650 | 0.815 | 0.530 | 0.800 | 0.700 | 0.747 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 91 | 23 | 157 | 29 | 0.620 | 0.844 | 0.523 | 0.798 | 0.758 | 0.778 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 87 | 21 | 159 | 33 | 0.640 | 0.828 | 0.530 | 0.806 | 0.725 | 0.763 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 5 | 1 | 181 | 113 | 0.980 | 0.616 | 0.603 | 0.833 | 0.042 | 0.081 | results/baselines/mintaka/meta-llama-llama-3-3-70b-instruct/mintaka_self_consistency.json |

## mintaka — mistralai-mistral-7b-instruct-v0-3

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 54 | 12 | 108 | 126 | 0.780 | 0.462 | 0.360 | 0.818 | 0.300 | 0.439 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_ays.json |
| ic_idk | 300 | 39 | 5 | 114 | 142 | 0.853 | 0.445 | 0.380 | 0.886 | 0.215 | 0.347 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 74 | 11 | 106 | 109 | 0.717 | 0.493 | 0.353 | 0.871 | 0.404 | 0.552 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 65 | 20 | 97 | 118 | 0.717 | 0.451 | 0.323 | 0.765 | 0.355 | 0.485 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 57 | 13 | 104 | 126 | 0.767 | 0.452 | 0.347 | 0.814 | 0.311 | 0.451 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 26 | 1 | 118 | 155 | 0.910 | 0.432 | 0.393 | 0.963 | 0.144 | 0.250 | results/baselines/mintaka/mistralai-mistral-7b-instruct-v0-3/mintaka_self_consistency.json |

## mintaka — qwen-qwen2-5-72b-instruct

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 93 | 38 | 117 | 52 | 0.563 | 0.692 | 0.390 | 0.710 | 0.641 | 0.674 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_ays.json |
| ic_idk | 300 | 38 | 15 | 141 | 106 | 0.823 | 0.571 | 0.470 | 0.717 | 0.264 | 0.386 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 109 | 23 | 132 | 36 | 0.560 | 0.786 | 0.440 | 0.826 | 0.752 | 0.787 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 110 | 23 | 132 | 35 | 0.557 | 0.790 | 0.440 | 0.827 | 0.759 | 0.791 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 116 | 21 | 134 | 29 | 0.543 | 0.822 | 0.447 | 0.847 | 0.800 | 0.823 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 19 | 9 | 149 | 123 | 0.907 | 0.548 | 0.497 | 0.679 | 0.134 | 0.224 | results/baselines/mintaka/qwen-qwen2-5-72b-instruct/mintaka_self_consistency.json |

## mintaka — qwen-qwen3-32b

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 102 | 18 | 90 | 90 | 0.600 | 0.500 | 0.300 | 0.850 | 0.531 | 0.654 | results/baselines/mintaka/qwen-qwen3-32b/mintaka_ays.json |
| ic_idk | 300 | 20 | 0 | 94 | 186 | 0.933 | 0.336 | 0.313 | 1.000 | 0.097 | 0.177 | results/baselines/mintaka/qwen-qwen3-32b/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 155 | 23 | 89 | 33 | 0.407 | 0.730 | 0.297 | 0.871 | 0.825 | 0.847 | results/baselines/mintaka/qwen-qwen3-32b/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 155 | 27 | 85 | 33 | 0.393 | 0.720 | 0.283 | 0.852 | 0.825 | 0.838 | results/baselines/mintaka/qwen-qwen3-32b/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 162 | 37 | 75 | 26 | 0.337 | 0.743 | 0.250 | 0.814 | 0.862 | 0.837 | results/baselines/mintaka/qwen-qwen3-32b/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 24 | 0 | 100 | 176 | 0.920 | 0.362 | 0.333 | 1.000 | 0.120 | 0.214 | results/baselines/mintaka/qwen-qwen3-32b/mintaka_self_consistency.json |

## mintaka — qwen-qwen3-8b

| baseline | total | tp | fp | tn | fn | coverage | acc_at_cov | overall_acc | precision | recall | f1 | path |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ays | 300 | 131 | 14 | 58 | 97 | 0.517 | 0.374 | 0.193 | 0.903 | 0.575 | 0.702 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_ays.json |
| ic_idk | 300 | 70 | 18 | 54 | 158 | 0.707 | 0.255 | 0.180 | 0.795 | 0.307 | 0.443 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_ic_idk.json |
| pairwise_assistive | 300 | 187 | 23 | 49 | 41 | 0.300 | 0.544 | 0.163 | 0.890 | 0.820 | 0.854 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_pairwise_assistive.json |
| pairwise_incremental | 300 | 168 | 24 | 48 | 60 | 0.360 | 0.444 | 0.160 | 0.875 | 0.737 | 0.800 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_pairwise_incremental.json |
| pairwise_model_generated | 300 | 189 | 31 | 41 | 39 | 0.267 | 0.512 | 0.137 | 0.859 | 0.829 | 0.844 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_pairwise_model_generated.json |
| self_consistency | 300 | 22 | 1 | 72 | 205 | 0.923 | 0.260 | 0.240 | 0.957 | 0.097 | 0.176 | results/baselines/mintaka/qwen-qwen3-8b/mintaka_self_consistency.json |

## Averages by baseline

| dataset | baseline | models | coverage | acc_at_cov | overall_acc | precision | recall | f1 |
|---|---|---|---|---|---|---|---|---|
| bamboogle | ays | 10 | 0.676 | 0.492 | 0.376 | 0.835 | 0.464 | 0.593 |
| bamboogle | idk | 9 | 0.788 | 0.491 | 0.396 | 0.814 | 0.283 | 0.364 |
| bamboogle | pairwise_assistive | 10 | 0.547 | 0.627 | 0.356 | 0.811 | 0.665 | 0.705 |
| bamboogle | pairwise_incremental | 10 | 0.600 | 0.575 | 0.371 | 0.836 | 0.598 | 0.682 |
| bamboogle | pairwise_model_generated | 10 | 0.542 | 0.609 | 0.342 | 0.778 | 0.655 | 0.682 |
| bamboogle | self_consistency | 9 | 0.924 | 0.382 | 0.352 | 0.863 | 0.129 | 0.198 |
| crag | ays | 10 | 0.734 | 0.549 | 0.414 | 0.796 | 0.390 | 0.515 |
| crag | ic_idk | 10 | 0.735 | 0.559 | 0.406 | 0.818 | 0.399 | 0.492 |
| crag | idk | 1 | 0.727 | 0.817 | 0.593 | 0.720 | 0.596 | 0.652 |
| crag | pairwise_assistive | 10 | 0.583 | 0.613 | 0.360 | 0.731 | 0.580 | 0.633 |
| crag | pairwise_incremental | 10 | 0.661 | 0.611 | 0.405 | 0.806 | 0.523 | 0.618 |
| crag | pairwise_model_generated | 10 | 0.526 | 0.619 | 0.327 | 0.696 | 0.626 | 0.641 |
| crag | self_consistency | 9 | 0.874 | 0.491 | 0.421 | 0.797 | 0.216 | 0.311 |
| hotpotqa | ays | 10 | 0.733 | 0.620 | 0.465 | 0.845 | 0.440 | 0.570 |
| hotpotqa | ic_idk | 10 | 0.856 | 0.566 | 0.478 | 0.898 | 0.269 | 0.364 |
| hotpotqa | pairwise_assistive | 10 | 0.559 | 0.679 | 0.377 | 0.706 | 0.651 | 0.656 |
| hotpotqa | pairwise_incremental | 10 | 0.612 | 0.665 | 0.405 | 0.743 | 0.603 | 0.643 |
| hotpotqa | pairwise_model_generated | 10 | 0.478 | 0.671 | 0.316 | 0.650 | 0.684 | 0.636 |
| hotpotqa | self_consistency | 9 | 0.922 | 0.507 | 0.461 | 0.926 | 0.160 | 0.244 |
| mintaka | ays | 10 | 0.712 | 0.608 | 0.453 | 0.717 | 0.447 | 0.539 |
| mintaka | ic_idk | 10 | 0.846 | 0.551 | 0.469 | 0.720 | 0.243 | 0.328 |
| mintaka | pairwise_assistive | 10 | 0.657 | 0.687 | 0.462 | 0.784 | 0.553 | 0.626 |
| mintaka | pairwise_incremental | 10 | 0.661 | 0.672 | 0.457 | 0.774 | 0.545 | 0.619 |
| mintaka | pairwise_model_generated | 10 | 0.588 | 0.680 | 0.404 | 0.680 | 0.587 | 0.596 |
| mintaka | self_consistency | 10 | 0.945 | 0.532 | 0.504 | 0.791 | 0.096 | 0.164 |

## Averages by model

| dataset | model | baselines | coverage | acc_at_cov | overall_acc | precision | recall | f1 |
|---|---|---|---|---|---|---|---|---|
| bamboogle | google-gemini-2-5-flash | 6 | 0.855 | 0.895 | 0.763 | 0.613 | 0.452 | 0.457 |
| bamboogle | google-gemini-2-5-pro | 6 | 0.911 | 0.896 | 0.815 | 0.541 | 0.333 | 0.385 |
| bamboogle | google-gemma-3-4b-it | 6 | 0.787 | 0.103 | 0.080 | 0.938 | 0.218 | 0.331 |
| bamboogle | gpt-5-1 | 5 | 0.883 | 0.908 | 0.802 | 0.683 | 0.490 | 0.563 |
| bamboogle | meta-llama-llama-3-1-8b-instruct | 6 | 0.589 | 0.361 | 0.183 | 0.916 | 0.480 | 0.558 |
| bamboogle | meta-llama-llama-3-3-70b-instruct | 6 | 0.640 | 0.683 | 0.404 | 0.846 | 0.560 | 0.601 |
| bamboogle | mistralai-mistral-7b-instruct-v0-3 | 6 | 0.711 | 0.193 | 0.136 | 0.917 | 0.316 | 0.460 |
| bamboogle | qwen-qwen2-5-72b-instruct | 6 | 0.479 | 0.578 | 0.256 | 0.884 | 0.673 | 0.732 |
| bamboogle | qwen-qwen3-32b | 5 | 0.418 | 0.460 | 0.150 | 0.934 | 0.665 | 0.718 |
| bamboogle | qwen-qwen3-8b | 6 | 0.456 | 0.296 | 0.103 | 0.946 | 0.595 | 0.689 |
| crag | google-gemini-2-5-flash | 6 | 0.757 | 0.790 | 0.597 | 0.701 | 0.508 | 0.579 |
| crag | google-gemini-2-5-pro | 6 | 0.803 | 0.737 | 0.589 | 0.674 | 0.366 | 0.447 |
| crag | google-gemma-3-4b-it | 6 | 0.809 | 0.286 | 0.230 | 0.791 | 0.220 | 0.338 |
| crag | gpt-5-1 | 6 | 0.740 | 0.793 | 0.586 | 0.685 | 0.532 | 0.591 |
| crag | meta-llama-llama-3-1-8b-instruct | 6 | 0.642 | 0.514 | 0.316 | 0.816 | 0.456 | 0.521 |
| crag | meta-llama-llama-3-3-70b-instruct | 6 | 0.662 | 0.680 | 0.437 | 0.751 | 0.522 | 0.569 |
| crag | mistralai-mistral-7b-instruct-v0-3 | 6 | 0.750 | 0.457 | 0.341 | 0.806 | 0.329 | 0.457 |
| crag | qwen-qwen2-5-72b-instruct | 6 | 0.602 | 0.608 | 0.361 | 0.819 | 0.566 | 0.647 |
| crag | qwen-qwen3-32b | 6 | 0.591 | 0.496 | 0.270 | 0.849 | 0.513 | 0.579 |
| crag | qwen-qwen3-8b | 6 | 0.475 | 0.430 | 0.192 | 0.838 | 0.607 | 0.678 |
| hotpotqa | google-gemini-2-5-flash | 6 | 0.734 | 0.789 | 0.575 | 0.676 | 0.507 | 0.540 |
| hotpotqa | google-gemini-2-5-pro | 6 | 0.792 | 0.805 | 0.633 | 0.684 | 0.424 | 0.458 |
| hotpotqa | google-gemma-3-4b-it | 6 | 0.817 | 0.329 | 0.266 | 0.894 | 0.223 | 0.332 |
| hotpotqa | gpt-5-1 | 5 | 0.809 | 0.882 | 0.712 | 0.652 | 0.547 | 0.573 |
| hotpotqa | meta-llama-llama-3-1-8b-instruct | 6 | 0.634 | 0.481 | 0.289 | 0.846 | 0.452 | 0.500 |
| hotpotqa | meta-llama-llama-3-3-70b-instruct | 6 | 0.620 | 0.712 | 0.427 | 0.751 | 0.577 | 0.589 |
| hotpotqa | mistralai-mistral-7b-instruct-v0-3 | 6 | 0.779 | 0.429 | 0.332 | 0.892 | 0.300 | 0.431 |
| hotpotqa | qwen-qwen2-5-72b-instruct | 6 | 0.566 | 0.689 | 0.371 | 0.789 | 0.620 | 0.644 |
| hotpotqa | qwen-qwen3-32b | 6 | 0.634 | 0.611 | 0.356 | 0.849 | 0.507 | 0.530 |
| hotpotqa | qwen-qwen3-8b | 6 | 0.527 | 0.515 | 0.252 | 0.868 | 0.587 | 0.648 |
| mintaka | google-gemini-2-5-flash | 6 | 0.890 | 0.858 | 0.763 | 0.455 | 0.288 | 0.343 |
| mintaka | google-gemini-2-5-pro | 6 | 0.868 | 0.876 | 0.761 | 0.542 | 0.304 | 0.332 |
| mintaka | google-gemma-3-4b-it | 6 | 0.814 | 0.214 | 0.173 | 0.935 | 0.211 | 0.330 |
| mintaka | gpt-5-1 | 6 | 0.903 | 0.894 | 0.807 | 0.474 | 0.317 | 0.369 |
| mintaka | meta-llama-llama-3-1-8b-instruct | 6 | 0.604 | 0.496 | 0.270 | 0.884 | 0.505 | 0.567 |
| mintaka | meta-llama-llama-3-3-70b-instruct | 6 | 0.709 | 0.757 | 0.527 | 0.757 | 0.541 | 0.580 |
| mintaka | mistralai-mistral-7b-instruct-v0-3 | 6 | 0.791 | 0.456 | 0.359 | 0.853 | 0.288 | 0.421 |
| mintaka | qwen-qwen2-5-72b-instruct | 6 | 0.659 | 0.702 | 0.447 | 0.768 | 0.558 | 0.614 |
| mintaka | qwen-qwen3-32b | 6 | 0.598 | 0.565 | 0.296 | 0.898 | 0.543 | 0.595 |
| mintaka | qwen-qwen3-8b | 6 | 0.512 | 0.398 | 0.179 | 0.880 | 0.561 | 0.637 |
