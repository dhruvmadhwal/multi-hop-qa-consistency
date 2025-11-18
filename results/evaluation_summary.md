# Mintaka & HotpotQA evaluation summary

## Consistency vs open-ended

| Dataset | Model | Regime | Comparisons | Equivalent | Non-equivalent | Equivalence rate |
|---------|-------|--------|-------------|------------|----------------|------------------|
| hotpotqa | google-gemini-2-5-flash | assistive | 300 | 192 | 108 | 0.640 |
| hotpotqa | google-gemini-2-5-flash | incremental | 300 | 191 | 109 | 0.637 |
| hotpotqa | google-gemini-2-5-flash | model_generated | 300 | 44 | 256 | 0.147 |
| hotpotqa | google-gemini-2-5-pro | assistive | 300 | 214 | 86 | 0.713 |
| hotpotqa | google-gemma-3-4b-it | assistive | 300 | 83 | 217 | 0.277 |
| hotpotqa | google-gemma-3-4b-it | incremental | 300 | 69 | 231 | 0.230 |
| hotpotqa | google-gemma-3-4b-it | model_generated | 300 | 0 | 300 | 0.000 |
| hotpotqa | meta-llama-llama-3-1-8b-instruct | assistive | 300 | 105 | 195 | 0.350 |
| hotpotqa | meta-llama-llama-3-1-8b-instruct | incremental | 300 | 91 | 209 | 0.303 |
| hotpotqa | meta-llama-llama-3-1-8b-instruct | model_generated | 300 | 0 | 300 | 0.000 |
| mintaka | google-gemini-2-5-flash | assistive | 300 | 259 | 41 | 0.863 |
| mintaka | google-gemini-2-5-flash | incremental | 300 | 264 | 36 | 0.880 |
| mintaka | google-gemini-2-5-flash | model_generated | 300 | 124 | 176 | 0.413 |
| mintaka | google-gemini-2-5-pro | assistive | 300 | 273 | 27 | 0.910 |
| mintaka | google-gemini-2-5-pro | incremental | 300 | 278 | 22 | 0.927 |
| mintaka | google-gemini-2-5-pro | model_generated | 300 | 137 | 163 | 0.457 |
| mintaka | google-gemma-3-4b-it | assistive | 300 | 64 | 236 | 0.213 |
| mintaka | google-gemma-3-4b-it | incremental | 300 | 33 | 267 | 0.110 |
| mintaka | google-gemma-3-4b-it | model_generated | 300 | 0 | 300 | 0.000 |
| mintaka | meta-llama-llama-3-1-8b-instruct | assistive | 299 | 108 | 191 | 0.361 |
| mintaka | meta-llama-llama-3-1-8b-instruct | incremental | 299 | 69 | 230 | 0.231 |
| mintaka | meta-llama-llama-3-1-8b-instruct | model_generated | 299 | 0 | 299 | 0.000 |
| mintaka | meta-llama-llama-3-3-70b-instruct | assistive | 300 | 173 | 127 | 0.577 |
| mintaka | meta-llama-llama-3-3-70b-instruct | incremental | 300 | 195 | 105 | 0.650 |
| mintaka | meta-llama-llama-3-3-70b-instruct | model_generated | 300 | 25 | 275 | 0.083 |
| mintaka | mistralai-mistral-7b-instruct-v0-3 | assistive | 300 | 113 | 187 | 0.377 |
| mintaka | mistralai-mistral-7b-instruct-v0-3 | incremental | 300 | 77 | 223 | 0.257 |
| mintaka | mistralai-mistral-7b-instruct-v0-3 | model_generated | 300 | 0 | 300 | 0.000 |
| mintaka | qwen-qwen2-5-72b-instruct | assistive | 300 | 166 | 134 | 0.553 |
| mintaka | qwen-qwen2-5-72b-instruct | incremental | 300 | 156 | 144 | 0.520 |
| mintaka | qwen-qwen2-5-72b-instruct | model_generated | 300 | 0 | 300 | 0.000 |
| mintaka | qwen-qwen3-8b | assistive | 300 | 89 | 211 | 0.297 |
| mintaka | qwen-qwen3-8b | incremental | 300 | 47 | 253 | 0.157 |
| mintaka | qwen-qwen3-8b | model_generated | 300 | 0 | 300 | 0.000 |

## Correctness vs DSL gold

| Dataset | Model | Regime | Evaluated | Correct | Incorrect | Not meaningful | Accuracy |
|---------|-------|--------|-----------|---------|-----------|----------------|----------|
| hotpotqa | google-gemini-2-5-flash | assistive | 291 | 167 | 106 | 18 | 0.574 |
| hotpotqa | google-gemini-2-5-flash | incremental | 296 | 180 | 106 | 10 | 0.608 |
| hotpotqa | google-gemini-2-5-flash | model_generated | 290 | 141 | 108 | 41 | 0.486 |
| hotpotqa | google-gemini-2-5-flash | open_ended | 296 | 203 | 91 | 2 | 0.686 |
| hotpotqa | google-gemini-2-5-pro | assistive | 296 | 187 | 87 | 22 | 0.632 |
| hotpotqa | google-gemma-3-4b-it | assistive | 298 | 69 | 218 | 11 | 0.232 |
| hotpotqa | google-gemma-3-4b-it | incremental | 296 | 78 | 214 | 4 | 0.264 |
| hotpotqa | google-gemma-3-4b-it | model_generated | 290 | 47 | 190 | 53 | 0.162 |
| hotpotqa | google-gemma-3-4b-it | open_ended | 296 | 87 | 209 | 0 | 0.294 |
| hotpotqa | meta-llama-llama-3-1-8b-instruct | assistive | 295 | 92 | 180 | 23 | 0.312 |
| hotpotqa | meta-llama-llama-3-1-8b-instruct | incremental | 10 | 3 | 7 | 0 | 0.300 |
| mintaka | google-gemini-2-5-flash | assistive | 295 | 246 | 44 | 5 | 0.834 |
| mintaka | google-gemini-2-5-flash | incremental | 289 | 238 | 48 | 3 | 0.824 |
| mintaka | google-gemini-2-5-flash | model_generated | 293 | 224 | 58 | 11 | 0.765 |
| mintaka | google-gemini-2-5-flash | open_ended | 295 | 245 | 49 | 1 | 0.831 |
| mintaka | google-gemini-2-5-pro | assistive | 300 | 109 | 14 | 177 | 0.363 |
| mintaka | google-gemini-2-5-pro | incremental | 293 | 248 | 45 | 0 | 0.846 |
| mintaka | google-gemini-2-5-pro | model_generated | 296 | 149 | 116 | 31 | 0.503 |
| mintaka | google-gemini-2-5-pro | open_ended | 298 | 253 | 44 | 1 | 0.849 |
| mintaka | google-gemma-3-4b-it | assistive | 292 | 122 | 160 | 10 | 0.418 |
| mintaka | google-gemma-3-4b-it | incremental | 297 | 112 | 184 | 1 | 0.377 |
| mintaka | google-gemma-3-4b-it | model_generated | 294 | 74 | 207 | 13 | 0.252 |
| mintaka | google-gemma-3-4b-it | open_ended | 291 | 56 | 232 | 3 | 0.192 |
| mintaka | meta-llama-llama-3-1-8b-instruct | assistive | 296 | 158 | 133 | 5 | 0.534 |
| mintaka | meta-llama-llama-3-1-8b-instruct | incremental | 291 | 163 | 122 | 6 | 0.560 |
| mintaka | meta-llama-llama-3-1-8b-instruct | model_generated | 288 | 85 | 151 | 52 | 0.295 |
| mintaka | meta-llama-llama-3-1-8b-instruct | open_ended | 293 | 96 | 196 | 1 | 0.328 |
| mintaka | meta-llama-llama-3-3-70b-instruct | assistive | 295 | 200 | 51 | 44 | 0.678 |
| mintaka | meta-llama-llama-3-3-70b-instruct | incremental | 295 | 219 | 75 | 1 | 0.742 |
| mintaka | meta-llama-llama-3-3-70b-instruct | model_generated | 288 | 204 | 72 | 12 | 0.708 |
| mintaka | meta-llama-llama-3-3-70b-instruct | open_ended | 296 | 180 | 116 | 0 | 0.608 |
| mintaka | mistralai-mistral-7b-instruct-v0-3 | assistive | 298 | 165 | 107 | 26 | 0.554 |
| mintaka | mistralai-mistral-7b-instruct-v0-3 | incremental | 295 | 151 | 142 | 2 | 0.512 |
| mintaka | mistralai-mistral-7b-instruct-v0-3 | model_generated | 296 | 109 | 166 | 21 | 0.368 |
| mintaka | mistralai-mistral-7b-instruct-v0-3 | open_ended | 293 | 117 | 155 | 21 | 0.399 |
| mintaka | qwen-qwen2-5-72b-instruct | assistive | 296 | 197 | 97 | 2 | 0.666 |
| mintaka | qwen-qwen2-5-72b-instruct | incremental | 292 | 206 | 86 | 0 | 0.705 |
| mintaka | qwen-qwen2-5-72b-instruct | model_generated | 291 | 186 | 95 | 10 | 0.639 |
| mintaka | qwen-qwen2-5-72b-instruct | open_ended | 292 | 155 | 137 | 0 | 0.531 |
| mintaka | qwen-qwen3-8b | assistive | 298 | 111 | 183 | 4 | 0.372 |
| mintaka | qwen-qwen3-8b | incremental | 299 | 97 | 198 | 4 | 0.324 |
| mintaka | qwen-qwen3-8b | model_generated | 297 | 80 | 191 | 26 | 0.269 |
| mintaka | qwen-qwen3-8b | open_ended | 296 | 72 | 223 | 1 | 0.243 |
