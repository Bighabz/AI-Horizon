# How this project handles security

Last checked against the code: 2026-12-24

| Area | What the code does |
| --- | --- |
| **Secrets** | Keys and database logins are read from environment variables. `.env` is ignored by Git; only `.env.example`, with placeholder values, is tracked. A scan of the full Git history with two scanners (gitleaks and trufflehog) found no real key. |
| **Admin routes** | Need an `X-Admin-Key` header, compared in constant time. |
| **Public health check** | `/api/health` returns only a status. The configuration summary needs the admin key. |
| **API documentation** | The interactive pages are off unless `ENABLE_API_DOCS=1` is set. |
| **Submitted links** | Only public internet addresses are fetched. Every redirect is checked again and the resolved address is pinned, so the server cannot be steered to a private network. |
| **Uploads** | Limited to 10 MB. |
| **Request limits** | Search, chat, submission, and upload routes are rate limited for each visitor. |
| **Browser access** | Cross-site requests are accepted only from a fixed list of addresses. |

`tests/test_public_url.py` and `tests/test_api_privacy.py` cover the link checks and the private routes.

To report a problem, follow [SECURITY.md](../../SECURITY.md).
