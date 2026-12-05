# secrets/

Local secret files read by Docker Compose. Create them with `scripts/make_secrets.sh`.

| File | Used by | Purpose |
|---|---|---|
| `audio_kek` | api, worker | Key-encryption key that wraps each recording's own key (D-45) |
| `admin_password` | api (first start only) | Password for the first admin account |

Everything in this folder except this README is git-ignored. Do not commit, email or paste these files.
Losing `audio_kek` only affects audio not yet processed; it never affects stored results.
