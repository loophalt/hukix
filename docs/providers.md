# Provider setup guides

Hukix is bring-your-own-key: pick a hosted provider and give it an API
key, point it at any OpenAI-compatible endpoint, or run a local model
through a local preset (Ollama, LM Studio, llama.cpp, vLLM) with no
key at all. This guide covers every provider the
CLI accepts — where to get a key, which environment variables it reads,
the default model, known limitations, and the three failures you are
most likely to hit (auth, rate limit, model not found).

Inside a session, `/doctor` prints the provider and model in use,
whether the relevant key variable is set (never its value), and a link
back to this guide.

## All providers at a glance

| Provider (`--provider`) | API key env var | Default model | Tool calling | Vision |
|---|---|---|---|---|
| `anthropic` | `ANTHROPIC_API_KEY` | `claude-sonnet-4-5` | Yes (native `tool_use`) | Yes |
| `openai` | `OPENAI_API_KEY` | `gpt-4.1` | Yes (function calling) | Yes |
| `openai-compatible` | `OPENAI_API_KEY` (+ `OPENAI_BASE_URL`) | `gpt-4.1` | Model-dependent | Model-dependent |
| `gemini` | `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) | `gemini-3-flash-preview` | Yes (function declarations) | Yes |
| `moonshot` | `MOONSHOT_API_KEY` | `kimi-k3` | Model-dependent | Model-dependent |
| `groq` | `GROQ_API_KEY` | `openai/gpt-oss-120b` | Model-dependent | Model-dependent |
| `openrouter` | `OPENROUTER_API_KEY` | `nvidia/nemotron-3-ultra-550b-a55b:free` | Model-dependent | Model-dependent |
| `mistral` | `MISTRAL_API_KEY` | `codestral-latest` | Model-dependent | Model-dependent |
| `deepseek` | `DEEPSEEK_API_KEY` | `deepseek-chat` | Model-dependent | Model-dependent |
| `xai` | `XAI_API_KEY` | `grok-4.7` | Model-dependent | Model-dependent |
| `ollama` | none (local) | `qwen2.5-coder` | Model-dependent | No |
| `lmstudio` | none (local) | `local-model` (loaded model) | Model-dependent | No |
| `llamacpp` | none (local) | `local-model` (loaded model) | Model-dependent | No |
| `vllm` | none (local) | `local-model` (set `--model`) | Model-dependent | No |

Two columns need a footnote:

- **Tool calling.** Hukix always sends its tool definitions. The
  native Anthropic, OpenAI and Gemini providers speak each API's own
  tool format; Moonshot, Groq, OpenRouter, Mistral, DeepSeek, the local presets
  and generic
  OpenAI-compatible endpoints all go through the OpenAI function-calling
  format. Whether calls actually come back depends on the model you
  pick on those providers — choose a model that advertises tool/function
  calling, or the agent can only chat and cannot touch files.
- **Vision.** `view_image` sends a local image (png, jpg, gif, webp)
  to the model in the provider's native image format, so the model can
  look at a screenshot, a mockup, or an image asset — use it to
  visually verify a site after building it. Anthropic, OpenAI and
  Gemini receive the image natively; OpenAI-compatible endpoints and
  Moonshot, Groq, OpenRouter, Mistral and DeepSeek depend on the model you pick
  (choose one that advertises vision). The local presets report no
  vision: their default models are text-only, so `view_image` refuses
  with a clear error instead of sending an image the runtime would
  reject. Images over 5 MB, or with a long edge over 1568 px, are
  downscaled when Pillow is installed and otherwise refused with the
  stated limit.

## Choosing a provider and model

```bash
hukix --provider groq                 # explicit, per run
export HUKIX_PROVIDER=groq            # explicit, per shell
```

Or pin both in `.hukix.json` in the project root:

```json
{"provider": "groq", "model": "openai/gpt-oss-120b"}
```

Precedence: `--provider` beats the config file, which beats
`HUKIX_PROVIDER` (the legacy name `LOOPHALT_AGENT_PROVIDER` also
works). With none of those set, Hukix auto-detects from whichever key
is present, in this order: `ANTHROPIC_API_KEY`, then `OPENAI_API_KEY`,
then `GEMINI_API_KEY` / `GOOGLE_API_KEY`. **Moonshot, Groq, OpenRouter,
Mistral, DeepSeek and the local presets are never auto-detected** — setting only
`GROQ_API_KEY` and running plain `hukix` still ends with "no provider
available", so select those explicitly.

The model resolves the same way: `--model` beats the config file, which
beats `HUKIX_MODEL` (legacy: `LOOPHALT_AGENT_MODEL`), which beats the
provider default in the table above. A stale `HUKIX_MODEL` from
another provider is a classic cause of "model not found" — check it
first. `/model` shows the current provider and model in a session, and
`/model <name>` switches for the rest of the session. With a local
preset, bare `/model` also lists the models the runtime reports from
its OpenAI-compatible `GET /models` endpoint, so the choices come from
the server itself; if the server is down it prints one line saying so

### Cheap model for compaction and sub-agents

Compaction summaries and sub-agent turns are cheap work: they do not
need the main model's quality, but they bill at its price. Point them
at a smaller model on the same provider instead:

```bash
hukix --small-model claude-haiku-4-5   # per run
export HUKIX_SMALL_MODEL=claude-haiku-4-5   # per shell
```

Or pin it in `.hukix.json`: `{"small_model": "claude-haiku-4-5"}`.
Precedence matches the main model: `--small-model` beats the config
file, which beats `HUKIX_SMALL_MODEL` (legacy:
`LOOPHALT_AGENT_SMALL_MODEL`). Unset means the main model does that
work too, exactly as before. A single `spawn_agent` / `spawn_agents`
call can still override the model for that child with its `model`
argument. The small model must exist on the same provider — a name
from another provider fails with "model not found", just like a wrong
`--model` would.
and changes nothing.

Inside the Muse environment, most providers can also fall back to
a connected account when their env var is unset: OpenAI (plain `openai`
only, no custom base URL), Gemini, Moonshot, Groq, OpenRouter,
Mistral and DeepSeek. Anthropic and the local presets have no such fallback, and
neither does a generic OpenAI-compatible endpoint. Outside Muse,
the env var (or no key, for a local preset) is the only route.

## How provider errors look

- A missing key fails before any network call, with the variable named:
  `error: GROQ_API_KEY is not set`.
- A provider failure is classified into one kind — `auth`,
  `rate-limit`, `context-overflow`, `model-not-found`, `network` or
  `unknown` — and reported as one line with the concrete next step,
  e.g. `provider error (auth): The provider rejected the API key.
  Next step: Check the key for this provider (docs/providers.md) and
  retry.` The classification comes from the HTTP status and the
  provider's own error payload (Anthropic `authentication_error` /
  `rate_limit_error`, OpenAI `context_length_exceeded` /
  `insufficient_quota`, Gemini `RESOURCE_EXHAUSTED`), so the same
  failure reads the same way on every provider.
- A `context-overflow` is special: the turn compacts the conversation
  and retries the call once instead of stopping at a dead end. If the
  transcript is too short to compact, the error tells you to run
  `/compact` and retry.
- Transient failures (HTTP 429 and 5xx, network errors) are retried
  with exponential backoff, honouring the provider's `Retry-After`
  header when it sends one. Other 4xx errors are not retried: they need
  a fix, not a wait.
- `--verbose` (or `--debug-file <path>`) logs provider requests,
  responses and retries with API keys redacted, which is safe to paste
  into a bug report.

## Anthropic

- **Get a key:** create one in the Anthropic Console
  (https://console.anthropic.com) under API keys.
- **Configure:**

  ```bash
  export ANTHROPIC_API_KEY=...
  hukix                     # auto-detected, or: hukix --provider anthropic
  ```

- **Endpoint / default model:** `https://api.anthropic.com/v1/messages`,
  default model `claude-sonnet-4-5`. The endpoint is fixed in code —
  there is no base-URL override and no connected-account fallback.
- **Limitations:** hosted API usage is billed per token and may require
  credits or a billing method on the account before calls succeed.
  Responses are capped at 8,192 output tokens per call.
- **Prompt caching:** the system prompt is sent as a cached text block
  and a cache breakpoint is placed on the last tool spec and on the
  last message, so the stable prefix (system prompt, tools, history
  so far) is served from the cache on the next turn instead of being
  billed at full price. The per-turn `[tokens: ...]` line shows how
  many input tokens came from the cache (`[tokens: N in (M cached) /
  K out]`), from the `cache_read_input_tokens` the API reports; the
  spend estimate still prices all input tokens at the full rate.

Troubleshooting:

- **Auth:** `ANTHROPIC_API_KEY is not set` means the variable is missing
  from the shell that launched Hukix. HTTP 401/403 means the key was
  rejected — check for a truncated paste, and that the key belongs to
  an account with API access. Note the auto-detection order: if
  `ANTHROPIC_API_KEY` is set, Anthropic wins over OpenAI/Gemini keys
  even when you meant to use those.
- **Rate limit:** HTTP 429 is retried with backoff. If it persists, the
  account's rate limit or credit balance is the bottleneck — check both
  in the Console, or wait for the limit window to reset.
- **Model not found:** HTTP 404 usually means the model name is wrong
  or not available to your account. Check `--model` / `HUKIX_MODEL`
  for a leftover name from another provider; unset it to fall back to
  `claude-sonnet-4-5`.

## OpenAI

- **Get a key:** create one on the OpenAI platform
  (https://platform.openai.com) under API keys.
- **Configure:**

  ```bash
  export OPENAI_API_KEY=...
  hukix                     # auto-detected, or: hukix --provider openai
  ```

- **Endpoint / default model:** `https://api.openai.com/v1`, default
  model `gpt-4.1`. Inside Muse, a connected OpenAI account is
  used when `OPENAI_API_KEY` is unset (only with no custom base URL).
- **Limitations:** OpenAI has no free tier for the API — generation
  stops at a billing gate (HTTP 429, credit balance exhausted) until
  credits are added, even though the same key may still authenticate.

Troubleshooting:

- **Auth:** `OPENAI_API_KEY is not set`, or HTTP 401 for a rejected key.
  A key for a *compatible* endpoint (OpenRouter, a local server, …)
  will not authenticate against api.openai.com — use
  `--provider openai-compatible` with `OPENAI_BASE_URL` for those.
- **Rate limit:** HTTP 429 is retried with backoff, but a 429 that
  mentions quota or credits is a billing state, not a speed limit:
  add credits on the platform and retry.
- **Model not found:** HTTP 404 — the model name does not exist or your
  account cannot access it. Check `HUKIX_MODEL` for leftovers; the
  default is `gpt-4.1`.

### Any OpenAI-compatible endpoint

`--provider openai-compatible` (alias `compatible`) talks the OpenAI
chat-completions format to a base URL you supply — OpenRouter, NVIDIA
NIM, LM Studio and similar:

```bash
export OPENAI_API_KEY=...                 # the endpoint's key
export OPENAI_BASE_URL=https://.../v1     # the endpoint's base URL
hukix --provider openai-compatible --model <model-the-endpoint-serves>
```

The default model is still `gpt-4.1`, which most endpoints do not
serve, so set `--model` (or `HUKIX_MODEL`) to a model the endpoint
actually offers. Tool calling works only if that model supports
function calling. There is no connected-account fallback for custom
endpoints. For a local runtime, prefer its preset below (`ollama`,
`lmstudio`, `llamacpp`, `vllm`) — presets need no key, where this
route insists on `OPENAI_API_KEY` being set to something.

## Gemini

- **Get a key:** create one in Google AI Studio
  (https://aistudio.google.com).
- **Configure:**

  ```bash
  export GEMINI_API_KEY=...   # GOOGLE_API_KEY is accepted too
  hukix                     # auto-detected, or: hukix --provider gemini
  ```

- **Endpoint / default model:** the AI Studio `generateContent` API at
  `https://generativelanguage.googleapis.com/v1beta`, default model
  `gemini-3-flash-preview`. Inside Muse, a connected Gemini
  account is used when neither key variable is set.
- **Limitations:** the default is a *preview* model name, so it can be
  renamed or retired by Google; if it starts failing, pin a current
  model with `--model`. Free-tier keys exist, but availability depends
  on the project: a key whose project has no free tier returns HTTP 403
  on generation even though it authenticates, and free tiers generally
  come with tighter rate limits and their own data-use terms — check
  AI Studio for the terms that apply to your key.
- **Quirk, handled for you:** Gemini 3 attaches a `thoughtSignature` to
  every function call and rejects the next turn (HTTP 400) if it is not
  echoed back verbatim. Hukix captures and replays it automatically;
  you only need to know this if you are reading provider code or logs.
- **Prompt caching:** on models that support explicit caching
  (Gemini 3 / 2.5 / 2.0 / 1.5 families) Hukix creates one explicit
  context cache holding the system instruction and the tool
  declarations — the part of every request that never changes — and
  sends only the conversation with it, so the stable prefix is billed
  at the cache-read rate. The cache is created once per session and
  reused; when the model does not support explicit caching, the
  prefix is under the model's minimum cache size, or the create
  fails, requests fall back to plain `generateContent` calls and
  implicit caching still applies. The per-turn `[tokens: ...]` line
  shows how many input tokens came from the cache, from the
  `cachedContentTokenCount` the API reports.

Troubleshooting:

- **Auth:** `GEMINI_API_KEY is not set` (neither variable present), or
  HTTP 400/403 for a rejected key. A 403 that mentions the free tier is
  a project billing state, not a bad key — enable billing on the
  project or use a key from a project with free-tier access.
- **Rate limit:** HTTP 429 is retried with backoff. Free-tier keys hit
  their caps quickly during an agent run (one task is many calls);
  wait for the window to reset or move the project to a paid tier.
- **Model not found:** HTTP 404 — most often the preview default has
  been renamed, or `HUKIX_MODEL` holds another provider's model name.
  Set `--model` to a model your key can list in AI Studio.

## Moonshot (Kimi)

- **Get a key:** create one in Moonshot AI's API console.
- **Configure:**

  ```bash
  export MOONSHOT_API_KEY=...
  hukix --provider moonshot     # never auto-detected
  ```

- **Endpoint / default model:** `https://api.moonshot.ai/v1`
  (OpenAI-compatible), default model `kimi-k3`. Inside Muse, a
  connected Moonshot account is used when `MOONSHOT_API_KEY` is unset.
- **Limitations:** generation needs a positive account balance. With an
  empty balance the key still authenticates and lists models, but calls
  stop at the billing gate: HTTP 429, account suspended for
  insufficient balance.

Troubleshooting:

- **Auth:** `MOONSHOT_API_KEY is not set`, or HTTP 401 for a rejected
  key. If plain `hukix` says "no provider available" despite the key
  being set, that is the auto-detection rule — add
  `--provider moonshot`.
- **Rate limit:** HTTP 429 is retried with backoff, but a 429 naming
  insufficient balance will not clear by waiting — recharge the
  account.
- **Model not found:** check the name against what your account can
  list (for example `kimi-k3`); a leftover `HUKIX_MODEL` from another
  provider is the usual culprit.

## Groq

- **Get a key:** create one in the Groq Console
  (https://console.groq.com).
- **Configure:**

  ```bash
  export GROQ_API_KEY=...
  hukix --provider groq         # never auto-detected
  ```

- **Endpoint / default model:** `https://api.groq.com/openai/v1`
  (OpenAI-compatible), default model `openai/gpt-oss-120b`. Inside
  Muse, a connected Groq account is used when `GROQ_API_KEY` is
  unset.
- **Limitations:** a free tier exists and runs the agent end to end,
  but free-tier rate limits are easy to hit mid-task because one task
  is many calls. Model names are namespaced (`openai/gpt-oss-120b`) —
  the prefix is part of the name.
- **Quirk, handled for you:** Groq sits behind Cloudflare, which bans
  the default Python user agent outright (error 1010). Hukix sends a
  browser user agent on every provider call, so this needs no action —
  it is only worth knowing if you ever see a bare 403/1010 in logs from
  some other client.

Troubleshooting:

- **Auth:** `GROQ_API_KEY is not set`, or HTTP 401 for a rejected key.
  "No provider available" with the key set means auto-detection did not
  pick Groq (it never does) — add `--provider groq`.
- **Rate limit:** HTTP 429 is retried with backoff honouring
  `Retry-After`. Persistent 429s on the free tier mean the window's
  allowance is used up; wait, or upgrade the account.
- **Model not found:** HTTP 404 — check the full namespaced name,
  prefix included, against the models your account can list, and check
  `HUKIX_MODEL` for leftovers.

## OpenRouter

- **Get a key:** create one at https://openrouter.ai/keys.
- **Configure:**

  ```bash
  export OPENROUTER_API_KEY=...
  hukix --provider openrouter   # never auto-detected
  ```

- **Endpoint / default model:** `https://openrouter.ai/api/v1`
  (OpenAI-compatible; one key fronts hundreds of models), default model
  `nvidia/nemotron-3-ultra-550b-a55b:free` — a free model, so a fresh
  key works with no credits. Inside Muse, a connected OpenRouter
  account is used when `OPENROUTER_API_KEY` is unset.
- **Limitations:** free models (the `:free` suffix) are capped much
  tighter than paid ones — the free-tier key this provider was verified
  with allowed 50 free-model requests a day, which one long agent task
  can spend. Paid models need credits on the account. Tool calling
  depends on the model behind the slug; pick one that advertises it.

Troubleshooting:

- **Auth:** `OPENROUTER_API_KEY is not set`, or HTTP 401 for a rejected
  key. "No provider available" with the key set means auto-detection
  did not pick OpenRouter (it never does) — add
  `--provider openrouter`.
- **Rate limit:** HTTP 429 is retried with backoff. On a free model it
  usually means the daily free allowance is spent: wait for the reset,
  add credits, or switch `--model` to a paid slug.
- **Model not found:** HTTP 404 — OpenRouter slugs are exact, including
  the vendor prefix and any `:free` suffix. Copy the slug from the
  model page, and check `HUKIX_MODEL` for leftovers.

## Mistral

- **Get a key:** create one in the Mistral console
  (https://console.mistral.ai).
- **Configure:**

  ```bash
  export MISTRAL_API_KEY=...
  hukix --provider mistral      # never auto-detected
  ```

- **Endpoint / default model:** `https://api.mistral.ai/v1`
  (OpenAI-compatible), default model `codestral-latest`, Mistral's
  coding model. Inside Muse, a connected Mistral account is used
  when `MISTRAL_API_KEY` is unset.
- **Limitations:** generation needs an API subscription or budget on
  the account. Without one the key still authenticates and lists
  models, but calls stop at the billing gate: HTTP 402. The
  `-latest` suffix is a moving alias, so the exact model behind the
  default can change when Mistral updates it; pin a dated model name
  with `--model` if you need reproducibility.

Troubleshooting:

- **Auth:** `MISTRAL_API_KEY is not set`, or HTTP 401 for a rejected
  key. "No provider available" with the key set means auto-detection
  did not pick Mistral (it never does) — add `--provider mistral`.
- **Rate limit:** HTTP 429 is retried with backoff. HTTP 402 is not a
  rate limit at all — it is the billing gate; add a subscription or
  budget in the console.
- **Model not found:** HTTP 404 — check the name against the families
  your account can list (codestral, mistral-medium, ministral), and
  check `HUKIX_MODEL` for leftovers.

## DeepSeek

- **Get a key:** create one in the DeepSeek platform
  (https://platform.deepseek.com/api_keys).
- **Configure:**

  ```bash
  export DEEPSEEK_API_KEY=...
  hukix --provider deepseek     # never auto-detected
  ```

- **Endpoint / default model:** `https://api.deepseek.com/v1`
  (OpenAI-compatible), default model `deepseek-chat`, DeepSeek's
  general chat model. `deepseek-reasoner` is available with
  `--model deepseek-reasoner` when you want step-by-step reasoning,
  but it does not support tool calling — the agent cannot touch
  files on that model, so keep `deepseek-chat` for agent work.
  Inside Muse, a connected DeepSeek account is used
  when `DEEPSEEK_API_KEY` is unset.
- **Limitations:** DeepSeek is pay-as-you-go — an "Insufficient
  Balance" error means the account needs a top-up in the platform
  console, not a bad key.

Troubleshooting:

- **Auth:** `DEEPSEEK_API_KEY is not set`, or HTTP 401 for a rejected
  key. "No provider available" with the key set means auto-detection
  did not pick DeepSeek (it never does) — add `--provider deepseek`.
- **Rate limit:** HTTP 429 is retried with backoff. HTTP 402 means
  the balance ran out; top up the account in the platform console.
- **Model not found:** HTTP 404 — check the name against the models
  your account can list (`deepseek-chat`, `deepseek-reasoner`), and
  check `HUKIX_MODEL` for leftovers.

## xAI (Grok)

- **Get a key:** create one in the xAI console (https://console.x.ai).
- **Configure:**

  ```bash
  export XAI_API_KEY=...
  hukix --provider xai          # never auto-detected
  ```

- **Endpoint / default model:** `https://api.x.ai/v1`
  (OpenAI-compatible), default model `grok-4.7`. xAI's models page
  (https://docs.grok.com/developers/models) lists `grok-4.7` and says
  to use it for code. Other listed IDs such as `grok-4.6` can be
  passed with `--model`.
- **Tool calling / vision:** Hukix sends tool definitions in the
  OpenAI function-calling format; whether calls and image input work
  depends on the Grok model you pick, so check the model's listed
  capabilities.
- **Troubleshooting:**
  - **Auth:** `XAI_API_KEY is not set`, or HTTP 401 for a rejected key.
    `--provider xai` is required; auto-detection never picks xAI.
  - **Rate limit:** HTTP 429 is retried with backoff.
  - **Model not found:** HTTP 404 — check the name against the models
    your account can list, and check `HUKIX_MODEL` for leftovers.

## Local presets (no key): Ollama, LM Studio, llama.cpp, vLLM

One flag — or one config value, `{"provider": "lmstudio"}` in
`.hukix.json` — selects a local runtime preset: its default
OpenAI-compatible base URL, a default model, no API key (a dummy key
fills the header), a 24k-token context budget, and model discovery
(bare `/model` lists `GET {base}/models`). Explicit settings always
override the preset: `--model` / config `model` / `HUKIX_MODEL` beat
the default model, and for the base URL the per-preset variable beats
`OPENAI_BASE_URL`, which beats the preset default — so a preset on
another host or port is e.g.
`LMSTUDIO_BASE_URL=http://192.168.1.10:1234/v1 hukix --provider lmstudio`.
Presets assume the server needs no auth; `OPENAI_API_KEY` is ignored.
Tool calling depends on the loaded model on every preset — pick one
that advertises function calling, or the agent can only chat. If your
model has a larger context than 24k tokens, set
`HUKIX_CONTEXT_BUDGET` to its token count.

### Ollama

- **Get a key:** there is none. Install Ollama (https://ollama.com) and
  pull a coding model:

  ```bash
  ollama pull qwen2.5-coder
  hukix --provider ollama       # never auto-detected
  ```

- **Endpoint / default model:** `http://localhost:11434/v1`
  (OpenAI-compatible), default model `qwen2.5-coder`. Point
  `OLLAMA_BASE_URL` at another host or port if your Ollama server is
  not local. Everything runs on your own machine.

### LM Studio

- **Get a key:** there is none. Install LM Studio
  (https://lmstudio.ai), load a coding model, and start its local
  server (Developer tab → Start Server; default port 1234):

  ```bash
  hukix --provider lmstudio     # never auto-detected
  ```

- **Endpoint / default model:** `http://localhost:1234/v1`
  (OpenAI-compatible), default model `local-model` — LM Studio serves
  whichever model is loaded. Point `LMSTUDIO_BASE_URL` at another host
  or port, or pass `--model <id>` (bare `/model` lists the loaded
  models) to name one explicitly.

### llama.cpp server

- **Get a key:** there is none. Build llama.cpp
  (https://github.com/ggml-org/llama.cpp) and start its server with a
  coding model (default port 8080):

  ```bash
  llama-server -m <model.gguf> --port 8080
  hukix --provider llamacpp     # never auto-detected
  ```

- **Endpoint / default model:** `http://localhost:8080/v1`
  (OpenAI-compatible), default model `local-model` — the server serves
  the GGUF it was started with. Point `LLAMACPP_BASE_URL` at another
  host or port. Tool calling needs a model/template with function
  calling support (llama.cpp's `--jinja` chat-template handling).

### vLLM

- **Get a key:** there is none (start vLLM without `--api-key`).
  Serve a coding model with vLLM's OpenAI-compatible server (default
  port 8000):

  ```bash
  vllm serve <model-name> --port 8000
  hukix --provider vllm --model <model-name>   # never auto-detected
  ```

- **Endpoint / default model:** `http://localhost:8000/v1`
  (OpenAI-compatible), default model `local-model`. Unlike LM Studio
  and llama.cpp, vLLM serves models under their real names and rejects
  unknown ones, so set `--model` to the served name — or start the
  session and read it from bare `/model`, which lists what the server
  reports. Point `VLLM_BASE_URL` at another host or port.

Troubleshooting (all local presets):

- **Auth:** there is no key to get wrong. "Provider unreachable" means
  the local server is not running or its base-URL variable
  (`OLLAMA_BASE_URL`, `LMSTUDIO_BASE_URL`, `LLAMACPP_BASE_URL`,
  `VLLM_BASE_URL` — or `OPENAI_BASE_URL`) points at the wrong place —
  start the server and check the URL. Do not set `OPENAI_API_KEY` for
  these providers; it is ignored.
- **Rate limit:** none — it is your machine. If responses crawl, the
  model is too big for the hardware; load a smaller coding model and
  select it with `--model`.
- **Model not found:** the named model is not loaded/served. For
  Ollama run `ollama pull <model>` (default `qwen2.5-coder`); for the
  others load/serve the model first, then check bare `/model` for the
  exact ids the runtime reports and `--model` one of those.
