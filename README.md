## Website accounts

Set these environment variables before starting the server for the first time:

- `BEE_SECRET_KEY` — a long random value used to sign login sessions.
- `BEE_API_KEY` — the shared key required by camera requests.
- `BEE_ADMIN_USERNAME` — the initial administrator username.
- `BEE_ADMIN_PASSWORD` — the initial administrator password.

When the server starts with no account file, it creates the single administrator
from these variables. The account file is stored in
`ServerApplication/Api/users.json` and is ignored by Git. The administrator can
create regular accounts at `/register`; regular accounts cannot access that page.

Camera communication

Set `BEE_API_KEY` in the server environment (for local Docker Compose, add it to
`.env`). On each camera, create `apiKey.txt` next to `cameraSettings.py` and
write the same key as its only contents. The camera sends this key in the
`X-API-Key` header when uploading images and synchronizing settings.

## Reverse proxy

The web application supports being mounted under a URL prefix. Configure the
reverse proxy to remove that prefix from the forwarded request path. The
frontend uses relative resource and navigation URLs, so it does not depend on
the proxy sending `X-Forwarded-Prefix`. If the header is provided, Werkzeug
`ProxyFix` applies it; the application trusts one proxy for forwarded headers.
