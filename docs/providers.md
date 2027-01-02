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
back to this guide; `hukix doctor` runs the same checkup without
starting a session (see "Verify your setup" below).

## All providers at a glance

| Provider (`--provider`) | API key env var | Default model | Tool calling | Vision |
|---|---|---|---|---|
| `anthropic` | `ANTHROPIC_API_KEY` | `claude-sonnet-4-5` | Yes (native `tool_use`) | Yes |
| `openai` | `OPENAI_API_KEY` | `gpt-4.1` | Yes (function calling) | Yes |
| `openai-compatible` (alias `compatible`) | `OPENAI_API_KEY` (+ `OPENAI_BASE_URL`) | `gpt-4.1` | Model-dependent | Model-dependent |
| `gemini` | `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) | `gemini-3-flash-preview` | Yes (function declarations) | Yes |
| `moonshot` | `MOONSHOT_API_KEY` | `kimi-k3` | Model-dependent | Model-dependent |
| `groq` | `GROQ_API_KEY` | `openai/gpt-oss-120b` | Model-dependent | Model-dependent |
| `openrouter` | `OPENROUTER_API_KEY` | `nvidia/nemotron-3-ultra-550b-a55b:free` | Model-dependent | Model-dependent |
| `mistral` | `MISTRAL_API_KEY` | `codestral-latest` | Model-dependent | Model-dependent |
| `deepseek` | `DEEPSEEK_API_KEY` | `deepseek-chat` | Model-dependent | Model-dependent |
| `cerebras` | `CEREBRAS_API_KEY` | `gpt-oss-120b` | Model-dependent | Model-dependent |
| `fireworks` | `FIREWORKS_API_KEY` | `accounts/fireworks/models/gpt-oss-120b` | Model-dependent | Model-dependent |
| `iteracompute` | `ITERACOMPUTE_API_KEY` | `deepseek/deepseek-v4.1-flash` | Model-dependent | Model-dependent |
| `aiapi-network` | `AIAPI_NETWORK_API_KEY` | `deepseek-v4.1-flash` | Model-dependent | Model-dependent |
| `martllm` | `MARTLLM_API_KEY` | `deepseek/deepseek-v4.1-flash` | Model-dependent | Model-dependent |
| `leaplark` | `LEAPLARK_API_KEY` | `deepseek-v4.1-flash-1214` | Model-dependent | No (chat only) |
| `azure` | `AZURE_OPENAI_API_KEY` (+ `AZURE_OPENAI_ENDPOINT`) | `gpt-4.1` (deployment name) | Yes (function calling) | Model-dependent |
| `bedrock` | `AWS_ACCESS_KEY_ID` + `AWS_SECRET_ACCESS_KEY` | `us.anthropic.claude-sonnet-4-5-20250929-v1:0` | Yes (Converse `toolUse`) | Yes |
| `xai` | `XAI_API_KEY` | `grok-4.7` | Model-dependent | Model-dependent |
| `ollama` | none (local) | `qwen2.5-coder` | Model-dependent | No |
| `lmstudio` | none (local) | `local-model` (loaded model) | Model-dependent | No |
| `llamacpp` | none (local) | `local-model` (loaded model) | Model-dependent | No |
| `vllm` | none (local) | `local-model` (set `--model`) | Model-dependent | No |

Two columns need a footnote:

- **Tool calling.** Hukix always sends its tool definitions. The
  native Anthropic, OpenAI, Gemini and Bedrock providers speak each
  API's own tool format; Moonshot, Groq, OpenRouter, Mistral, DeepSeek, Cerebras, Fireworks, IteraCompute, AI API (aiapi.network), MartLLM, LeapLark, xAI, Azure OpenAI, the local presets
  and generic
  OpenAI-compatible endpoints all go through the OpenAI function-calling
  format. Whether calls actually come back depends on the model you
  pick on those providers — choose a model that advertises tool/function
  calling, or the agent can only chat and cannot touch files.
- **Vision.** `view_image` sends a local image (png, jpg, gif, webp)
  to the model in the provider's native image format, so the model can
  look at a screenshot, a mockup, or an image asset — use it to
  visually verify a site after building it. Anthropic, OpenAI,
  Gemini and Bedrock receive the image natively; OpenAI-compatible
  endpoints and Moonshot, Groq, OpenRouter, Mistral, DeepSeek,
  Cerebras, Fireworks, IteraCompute, AI API (aiapi.network), MartLLM, xAI and Azure OpenAI depend on
  the model you pick (choose one that advertises vision). The
  LeapLark preset is chat-only for now and reports no vision, so
  `view_image` refuses there instead of sending an image. The
  local presets report no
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
Mistral, DeepSeek, Cerebras, Fireworks, IteraCompute, AI API
(aiapi.network), MartLLM, LeapLark, xAI, Azure
OpenAI, Bedrock and the local presets are never auto-detected** — setting only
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
and changes nothing.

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

Inside the Muse environment, most providers can also fall back to
a connected account when their env var is unset: OpenAI (plain `openai`
only, no custom base URL), Gemini, Moonshot, Groq, OpenRouter,
Mistral, DeepSeek, Cerebras, Fireworks, IteraCompute, AI API
(aiapi.network), MartLLM and LeapLark. Anthropic and the local presets have no such fallback, and
neither does a generic OpenAI-compatible endpoint. Outside Muse,
the env var (or no key, for a local preset) is the only route.

## Verify your setup

Whichever provider you picked above, verify it the same way before
starting real work:

1. **Run the checkup.** With the key exported and the provider
   selected (`.hukix.json` or `HUKIX_PROVIDER` — `hukix doctor` takes
   no `--provider` flag):

   ```bash
   export GROQ_API_KEY=<redacted>
   HUKIX_PROVIDER=groq hukix doctor
   ```

   It checks the config file, that the provider's key variable is set
   (presence only — the value is never printed; local presets need no
   key), and that the endpoint answers a models-list request with
   that credential, plus MCP server startup and scanner availability.
   Each failing check prints the likely cause and the concrete fix.
   Exit code 0 means every check passed (warnings allowed); 1 means
   something failed, so it can gate scripts. Inside a session,
   `/doctor` runs the same checks against the provider that session
   actually started with — use it when you selected the provider with
   `--provider` for that run only.
2. **Read the endpoint result.** A 401/403 there means the credential
   was rejected (wrong or revoked key — see the provider's **Auth**
   notes below); a 404 means the endpoint answered but has no models
   list at that URL, so check `OPENAI_BASE_URL` or the local preset's
   base-URL variable; no answer at all from a local preset means the
   server is not running or is on another port.
3. **Send one real turn.** The checkup never sends a generation
   request, so a billing gate or a model your account cannot access
   only surfaces on the first turn:

   ```bash
   hukix --provider groq "Reply with the single word: ready"
   ```

   If that fails, the error is classified for you — see "How provider
   errors look" next, then the provider's troubleshooting notes.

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

## Cost estimates

Every turn prints its token usage with the estimated cost next to
it — `[tokens: 1234 in (89 cached) / 567 out · est. cost $0.0123]`
— and `/cost` shows the running session totals in the same form.
The dollar figure is always an estimate: it comes from a small
built-in price table of per-provider/model list prices (USD per 1M
tokens, `DEFAULT_PRICES` in `hukix.py`), and providers change
prices, so treat it as a budgeting aid, not a bill. Cached input
tokens are billed at the cheaper cached rate. Costs accumulate
across compaction and sub-agent runs, and are saved with the
session, so exports show the recorded estimate. Local providers
(`ollama`, `lmstudio`, `llamacpp`, `vllm`) are priced at $0; a
provider/model with no known price reports `est. cost unknown`
instead of an invented figure. Override prices in `.hukix.json`
with the `pricing` key — `"provider/model"` for one model or
`"provider"` for every model of a provider (see
docs/cli-reference.md).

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

## Cerebras

- **Get a key:** create one in the Cerebras Cloud console
  (https://cloud.cerebras.ai, API Keys in the left navigation).
- **Configure:**

  ```bash
export CEREBRAS_API_KEY=<redacted>
  hukix --provider cerebras     # never auto-detected
  ```

- **Endpoint / default model:** `https://api.cerebras.ai/v1`
  (OpenAI-compatible), default model `gpt-oss-120b`. Cerebras'
  Shared Inference catalogue is short — `gpt-oss-120b` and
  `qwen-3.8-27b` (the latter also accepts base64 PNG/JPEG image
  inputs) — and turns over as models are deprecated, so check the
  model catalogue in Cerebras' docs if a name stops working, and
  pick another with `--model`. Inside Muse, a connected
  Cerebras account is used when `CEREBRAS_API_KEY` is unset.
- **Limitations:** only exact model IDs from the catalogue are
  accepted on Shared Inference (other models need a Dedicated
  endpoint and its endpoint ID as `--model`). `gpt-oss-120b`
  rejects requests combining `tools` with `response_format`;
  Hukix sends tools only, so agent work is unaffected. Image
  inputs must be base64 data URIs, not external URLs.

Troubleshooting:

- **Auth:** `CEREBRAS_API_KEY is not set`, or HTTP 401 for a
  rejected key. "No provider available" with the key set means
  auto-detection did not pick Cerebras (it never does) — add
  `--provider cerebras`.
- **Rate limit:** HTTP 429 is retried with backoff; sustained
  limits mean the account's tier needs raising in the console.
- **Model not found:** HTTP 404 — the catalogue is short and
  models are deprecated, so check the name against the current
  catalogue (`gpt-oss-120b`, `qwen-3.8-27b`), and check
  `HUKIX_MODEL` for leftovers.

## Fireworks

- **Get a key:** create one in the Fireworks dashboard
  (https://app.fireworks.ai, API Keys).
- **Configure:**

  ```bash
  export FIREWORKS_API_KEY=<your key>
  hukix --provider fireworks    # never auto-detected
  ```

- **Endpoint / default model:**
  `https://api.fireworks.ai/inference/v1` (OpenAI-compatible, per
  Fireworks' "APIs and SDKs" docs page), default model
  `accounts/fireworks/models/gpt-oss-120b`. Serverless model ids
  take the form `accounts/fireworks/models/<name>`; pick any other
  catalogue id with `--model`. Inside Muse, a connected
  Fireworks account is used when `FIREWORKS_API_KEY` is unset.
- **Limitations:** tool calling and vision depend on the model you
  pick — choose a model that advertises tool/function calling, or
  the agent can only chat. On-demand deployments use the same base
  URL with the deployment resource name as `--model`.

Troubleshooting:

- **Auth:** `FIREWORKS_API_KEY is not set`, or HTTP 401 for a
  rejected key. "No provider available" with the key set means
  auto-detection did not pick Fireworks (it never does) — add
  `--provider fireworks`.
- **Rate limit:** HTTP 429 is retried with backoff; sustained
  limits mean the account's tier needs raising in the dashboard.
- **Model not found:** HTTP 404 — check the id against the model
  library (`accounts/fireworks/models/<name>`), and check
  `HUKIX_MODEL` for leftovers.

## IteraCompute

- **Get a key:** create one at https://iteracompute.com.
- **Configure:**

  ```bash
export ITERACOMPUTE_API_KEY=<redacted>
  hukix --provider iteracompute   # never auto-detected
  ```

- **Endpoint / default model:** `https://api.iteracompute.com/v1`
  (OpenAI-compatible), default model `deepseek/deepseek-v4.1-flash`.
  IteraCompute is a pay-as-you-go multi-model gateway, so the
  catalogue turns over — check the keyless
  `GET https://api.iteracompute.com/v1/models` listing if a name
  stops working, and pick another catalogue id with `--model`.
  Inside Muse, a connected IteraCompute account is used when
  `ITERACOMPUTE_API_KEY` is unset.
- **Limitations:** tool calling and vision depend on the model you
  pick — choose a catalogue model that advertises them, or the
  agent can only chat and cannot touch files.

Troubleshooting:

- **Auth:** `ITERACOMPUTE_API_KEY is not set`, or HTTP 401 for a
  rejected key. "No provider available" with the key set means
  auto-detection did not pick IteraCompute (it never does) — add
  `--provider iteracompute`.
- **Rate limit:** HTTP 429 is retried with backoff; a pay-as-you-go
  balance running out surfaces as an auth/payment error — top up
  the account.
- **Model not found:** HTTP 404 — model ids are exact catalogue
  slugs (e.g. `deepseek/deepseek-v4.1-flash`); check the current
  `/v1/models` listing and `HUKIX_MODEL` for leftovers.

## AI API (aiapi.network)

- **Get a key:** create one at https://aiapi.network.
- **Configure:**

  ```bash
  export AIAPI_NETWORK_API_KEY=<redacted>
  hukix --provider aiapi-network   # never auto-detected
  ```

- **Endpoint / default model:** `https://api.aiapi.network/v1`
  (OpenAI-compatible), default model `deepseek-v4.1-flash`.
  AI API is a hosted multi-model gateway with prepaid credit, so
  the catalogue turns over — check the model pages at
  https://aiapi.network if a name stops working, and pick another
  catalogue id with `--model`. Inside Muse, a connected
  AI API account is used when `AIAPI_NETWORK_API_KEY` is unset.
- **Limitations:** tool calling and vision depend on the model you
  pick — choose a catalogue model that advertises them, or the
  agent can only chat and cannot touch files.

Troubleshooting:

- **Auth:** `AIAPI_NETWORK_API_KEY is not set`, or HTTP 401 for a
  rejected key. "No provider available" with the key set means
  auto-detection did not pick AI API (it never does) — add
  `--provider aiapi-network`.
- **Rate limit:** HTTP 429 is retried with backoff; a prepaid
  balance running out, or a key/sub-key monthly limit being
  reached, surfaces as an auth/payment error — top up the account
  or raise the limit.
- **Model not found:** HTTP 404 — model ids are exact catalogue
  slugs (e.g. `deepseek-v4.1-flash`); check the current catalogue
  and `HUKIX_MODEL` for leftovers.

## MartLLM

- **Get a key:** create one at https://martllm.com/dashboard/keys.
- **Configure:**

  ```bash
  export MARTLLM_API_KEY=<redacted>
  hukix --provider martllm   # never auto-detected
  ```

- **Endpoint / default model:** `https://api.martllm.com/v1`
  (OpenAI-compatible), default model `deepseek/deepseek-v4.1-flash`.
  MartLLM is a hosted multi-model gateway with prepaid credit. Model
  ids are `maker/model` slugs; the public list
  (`https://api.martllm.com/v1/models`, no key needed) shows each
  model's price, context length and whether it takes `tools` and
  images. Pick another id with `--model`. Inside Muse, a connected
  MartLLM account is used when `MARTLLM_API_KEY` is unset.
- **Limitations:** tool calling and vision depend on the model you
  pick — choose one whose `supported_parameters` lists `tools` (and
  whose `input_modalities` lists `image` for `view_image`), or the
  agent can only chat and cannot touch files. The `/cost` row for
  the default model is an estimate; each reply's `usage.cost_usd`
  is what the call was billed.

Troubleshooting:

- **Auth:** `MARTLLM_API_KEY is not set`, or HTTP 401 for a
  rejected key. "No provider available" with the key set means
  auto-detection did not pick MartLLM (it never does) — add
  `--provider martllm`.
- **Rate limit:** HTTP 429 is retried with backoff. HTTP 402 means
  the prepaid balance ran out or the key hit its own spending
  limit — top up the account or raise the key's limit.
- **Model not found:** HTTP 404 — model ids are exact slugs
  (e.g. `deepseek/deepseek-v4.1-flash`); check the current
  `/v1/models` list and `HUKIX_MODEL` for leftovers.

## LeapLark

- **Get a key:** create one at https://leaplark.ai.
- **Configure:**

  ```bash
export LEAPLARK_API_KEY=<redacted>
  hukix --provider leaplark   # never auto-detected
  ```

- **Endpoint / default model:** the fixed origin
  `https://api.leaplark.ai/v1` (OpenAI-compatible), default model
  `deepseek-v4.1-flash-1214`. The preset is opt-in only: it is used
  only when selected, only `LEAPLARK_API_KEY` is read for it (another
  provider's key is never sent to this endpoint), a missing key fails
  before any request, and `--offline` refuses it like every hosted
  provider. Inside Muse, a connected LeapLark account is used when
  `LEAPLARK_API_KEY` is unset. Pick another catalogue id with
  `--model`.
- **Cost estimates:** `/cost` prices the default model at the dated
  peak rates from its LeapLark model page
  (https://leaplark.ai/models/detail/?model=deepseek-v4.1-flash-1214),
  checked 2027-01-02: input $0.1165, cached input $0.0023 and output
  $0.4661 per 1M tokens in the Mon-Fri 09:00-12:00 and 14:00-18:00
  Asia/Shanghai windows; the base rate outside those windows is about
  half on every column. That is an estimate only — actual charges are
  LeapLark's. To price at the base rates instead, override it in
  `.hukix.json`:

  ```json
  {"pricing": {"leaplark/deepseek-v4.1-flash-1214":
    {"input": 0.0583, "output": 0.2330, "cached_input": 0.0012}}}
  ```

- **Limitations:** chat only for now — no media support is claimed,
  so `view_image` refuses on this preset. Live tool-calling support
  and streaming usage on LeapLark still need verification; only
  mocked requests have been checked.

Troubleshooting:

- **Auth:** `LEAPLARK_API_KEY is not set`, or HTTP 401 for a rejected
  key. "No provider available" with the key set means auto-detection
  did not pick LeapLark (it never does) — add `--provider leaplark`.
- **Rate limit:** HTTP 429 is retried with backoff; a prepaid balance
  running out surfaces as an auth/payment error — top up the account.
- **Model not found:** HTTP 404 — model ids are exact catalogue ids
  (e.g. `deepseek-v4.1-flash-1214`); check the current catalogue and
  `HUKIX_MODEL` for leftovers.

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

### Offline mode: local models only

`--offline` (or `"offline": true` in `.hukix.json`, or
`HUKIX_OFFLINE=1`) restricts a run to local models (issue #389): it
implies `--no-network` and refuses every hosted provider at startup.
Only the four presets above and an OpenAI-compatible endpoint whose
base URL is loopback (`localhost`, `127.0.0.0/8`, `::1`) are
accepted, so pointing a preset at another machine
(`OLLAMA_BASE_URL=http://192.168.1.10:11434/v1`) is refused offline
even though it works online. With no provider named, offline mode
defaults to `ollama` rather than auto-detecting a hosted key, and
non-local `fallback_models` entries are skipped with a warning:

```bash
hukix --offline                                # ollama preset, no network
hukix --offline --provider lmstudio            # pick your runtime
hukix --offline --provider openai-compatible \
    --model <served-model>                     # OPENAI_BASE_URL must be loopback
```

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

## Azure OpenAI (`--provider azure`)

For teams whose models live in their own Azure resource. Azure routes
by **deployment**, not model id, so `--model` (or
`AZURE_OPENAI_DEPLOYMENT`) names your deployment:

```bash
export AZURE_OPENAI_API_KEY=...
export AZURE_OPENAI_ENDPOINT=https://<resource>.openai.azure.com
hukix --provider azure --model my-gpt-deployment
```

Requests go to
`{endpoint}/openai/deployments/{deployment}/chat/completions?api-version=2024-10-21`
with `api-key` auth; `AZURE_OPENAI_API_VERSION` overrides the version
and `AZURE_OPENAI_BASE_URL` is accepted as an endpoint alias. Tool
calling and streaming use the OpenAI dialect unchanged.

## AWS Bedrock (`--provider bedrock`)

For teams deploying inside AWS. Requests are SigV4-signed to the
Bedrock **Converse API** (`bedrock-runtime.{region}.amazonaws.com`),
including tool calls and streaming:

```bash
export AWS_ACCESS_KEY_ID=...
export AWS_SECRET_ACCESS_KEY=...
export AWS_REGION=us-east-1        # or AWS_DEFAULT_REGION
hukix --provider bedrock --model us.anthropic.claude-sonnet-4-5-20250929-v1:0
```

`--model` (or `BEDROCK_MODEL_ID`) is a Bedrock model id or
inference-profile id enabled in your account/region;
`AWS_SESSION_TOKEN` is honoured for temporary credentials. The
default model is `us.anthropic.claude-sonnet-4-5-20250929-v1:0`.
