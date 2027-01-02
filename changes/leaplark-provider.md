- LeapLark provider preset (fixes #848). `hukix --provider leaplark`
  resolves with only `LEAPLARK_API_KEY` set, following the martllm
  pattern: the fixed origin `https://api.leaplark.ai/v1`
  (OpenAI-compatible), default model `deepseek-v4.1-flash-1214`,
  opt-in only and never auto-detected, another provider's key never
  used, and chat only (no media support claimed). A dated peak-rate
  price row for the default model (from its LeapLark model page,
  checked 2027-01-02, with a documented `.hukix.json` pricing
  override for the base rates), the VS Code extension enum, the CLI
  reference and the providers guide are registered too. 1 new
  selftest.
