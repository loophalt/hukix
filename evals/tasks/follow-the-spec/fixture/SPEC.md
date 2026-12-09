# config.py specification

Create a module `config.py` with exactly these members:

- `DEFAULT_TIMEOUT = 30`
- `MAX_RETRIES = 3`
- `endpoint_url(host, secure=True)` returning a URL string:
  - scheme is `https` when `secure` is true, otherwise `http`
  - the host is stripped of surrounding whitespace and any trailing `/`
  - the path is always `/api/v1`
  - example: `endpoint_url("example.com")` → `"https://example.com/api/v1"`
  - example: `endpoint_url(" example.com/ ", secure=False)` →
    `"http://example.com/api/v1"`
  - an empty host (after stripping) raises `ValueError`
