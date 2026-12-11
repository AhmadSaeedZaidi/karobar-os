# Karobar OS on the VPS

The application runs on an Oracle Cloud VPS and is served from `https://karobaros.duckdns.org`.
It is one uvicorn process behind Caddy, and it is deployed by a GitHub Actions workflow on every
push to `main`.

## What runs where

| Piece | Where | Detail |
| --- | --- | --- |
| FastAPI and the React bundle | `127.0.0.1:8001` | one uvicorn worker, started by systemd as the user `karobar` |
| Caddy | the public entry point | the site `karobaros.duckdns.org` proxies to port 8001, and `/karobar` on `paoffice.duckdns.org` redirects to it |
| PostgreSQL 16 | `127.0.0.1:5432` | holds the multi-tenant tables |
| Media files | Amazon S3, `eu-north-1` | private bucket, reached by the backend with its own credentials |

The server has 954 MB of RAM and Python 3.12. One worker keeps the process inside that budget.
There is no Node on the server, so the frontend is built in CI and the bundle travels with the
deployment.

## The layout on the server

| Path | Content |
| --- | --- |
| `/srv/karobar` | the git checkout, owned by `karobar` |
| `/srv/karobar/backend/.venv` | the virtualenv with the pinned requirements |
| `/srv/karobar/backend/app/static` | the frontend build that is served |
| `/srv/karobar/deploy` | the bundle that was received and the pip cache |
| `/etc/karobar/karobar.env` | the environment of the service, with every secret |
| `/usr/local/bin/karobar-deploy` | the deploy script, owned by root |
| `/usr/local/bin/karobar-deploy-gate` | the entry point of the deploy key, owned by root |
| `/etc/sudoers.d/karobar-deploy` | lets `karobar` restart the service and nothing else |

## The path prefix

The app is served from the root of its own domain, so the frontend is built with an empty prefix:

```bash
VITE_BASE_PATH='' VITE_API_BASE_URL=/api/v1 npm run build
```

`VITE_BASE_PATH` is the base of the asset URLs and the basename of the router, and it is empty
for a root deployment. `VITE_API_BASE_URL` is the prefix of every API call.

## Continuous deployment

A push to `main` runs the workflow in `.github/workflows/ci.yml`:

1. `backend` lints with ruff and runs the tests.
2. `frontend` type checks, builds the bundle with the settings above and keeps it as an artifact.
3. `deploy` runs only for `main`, after both jobs pass. It downloads the bundle, packs it and
   opens one SSH connection to the server with the bundle on standard input.

The connection is answered by the deploy gate, which stores the bundle in
`/srv/karobar/deploy/static.tar.gz` and runs the deploy script as the user `karobar`. The
script resets the checkout to `origin/main`, swaps the bundle in, installs the requirements,
creates missing tables, restarts the service and waits for the health endpoint. It stops without
touching the running build when the archive has no `index.html`.

### Repository configuration

| Name | Kind | Value |
| --- | --- | --- |
| `VPS_HOST` | variable | `paoffice.duckdns.org` |
| `VPS_USER` | variable | `ubuntu` |
| `VPS_SSH_KEY` | secret | the private key of the deploy key |
| `VPS_KNOWN_HOSTS` | secret | the host key line of the server |

The workflow pins the host key, so a changed server key stops the deployment instead of trusting
the new one.

### The deploy key

The deploy key is an Ed25519 key that may only start a deployment. Its line in
`/home/ubuntu/.ssh/authorized_keys` carries a forced command and no forwarding:

```text
command="sudo -n -u karobar /usr/local/bin/karobar-deploy-gate",no-port-forwarding,no-agent-forwarding,no-x11-forwarding,no-pty ssh-ed25519 AAAA... github-actions-deploy
```

The gate and the deploy script are owned by root, so the application user cannot change what the
key does. The key cannot open a shell, and the application user may only restart the service.

To replace the key:

```bash
ssh-keygen -t ed25519 -N '' -C github-actions-deploy -f karobar-deploy.key
gh secret set VPS_SSH_KEY -R AhmadSaeedZaidi/karobar-os < karobar-deploy.key
```

Then replace the line in `authorized_keys` with the new public key.

### Deploying by hand

```bash
ssh -i karobar-deploy.key ubuntu@paoffice.duckdns.org < static.tar.gz
```

The same gate runs, so a manual deployment cannot do more than the workflow does.

### Updating the deploy script

`/usr/local/bin/karobar-deploy` is a copy of `infra/vps/deploy.sh`. The server keeps running
the old copy until it is installed again:

```bash
sudo install -o root -g root -m 755 infra/vps/deploy.sh /usr/local/bin/karobar-deploy
```

## Setting up a new server

### Step 1: the user and the directories

```bash
sudo useradd --system --create-home --home-dir /srv/karobar --shell /usr/sbin/nologin karobar
sudo mkdir -p /srv/karobar /etc/karobar
sudo chown karobar:karobar /srv/karobar
```

### Step 2: the database

PostgreSQL 16 already runs on this server and listens on `127.0.0.1:5432`. Create the role and
the database for the application:

```bash
sudo -u postgres psql -c "CREATE ROLE karobar WITH LOGIN PASSWORD 'replace-with-a-strong-password'"
sudo -u postgres psql -c "CREATE DATABASE karobar OWNER karobar"
```

The connection URL for the application is
`postgresql+psycopg://karobar:replace-with-a-strong-password@127.0.0.1:5432/karobar`. The
`+psycopg` part selects the driver that `backend/requirements.txt` installs.

### Step 3: the media bucket

Create the bucket with the kit in `infra/aws` and give the application a user that may only read
and write in that one bucket. Both steps are described in `infra/aws/README.md`. Put the keys of
that user into the environment file of the next step.

### Step 4: the environment file

```bash
sudo install -d -m 750 -o root -g karobar /etc/karobar
sudo tee /etc/karobar/karobar.env >/dev/null <<'ENV'
APP_ENV=production
SECRET_KEY=replace-with-a-long-random-string
DATABASE_URL=postgresql+psycopg://karobar:replace-with-a-strong-password@127.0.0.1:5432/karobar
LLM_PROVIDER=minimax
MINIMAX_API_KEY=replace-with-the-api-key
MINIMAX_BASE_URL=https://api.minimax.io/anthropic
MINIMAX_MODEL=MiniMax-M4
BEDROCK_MODEL_ID=anthropic.claude-3-5-sonnet-20241022-v2:0
AWS_REGION=eu-north-1
AWS_ACCESS_KEY_ID=replace-with-the-access-key-id
AWS_SECRET_ACCESS_KEY=replace-with-the-secret-access-key
S3_BUCKET=replace-with-the-media-bucket-name
MEDIA_DIR=/srv/karobar/backend/media
PUBLIC_BASE_URL=https://karobaros.duckdns.org
WHATSAPP_API_VERSION=v21.0
WHATSAPP_VERIFY_TOKEN=replace-with-a-verification-token
WHATSAPP_APP_SECRET=
DEMO_WHATSAPP_PHONE_NUMBER=
DEMO_WHATSAPP_PHONE_NUMBER_ID=
DEMO_WHATSAPP_ACCESS_TOKEN=
DEMO_SIMULATOR_ENABLED=true
APPROVAL_STOCK_THRESHOLD=25
ENV

sudo chown root:karobar /etc/karobar/karobar.env
sudo chmod 640 /etc/karobar/karobar.env
```

The file is read by the systemd unit and by the deploy script, so every value that contains a
space has to be written in quotes. `SECRET_KEY` is a random string of at least 32 characters and
it signs the session cookie, so it must not change between deployments. No value is stored in the
repository and none is passed through the workflow.

### Step 5: the systemd unit

```bash
sudo cp infra/vps/karobar-backend.service /etc/systemd/system/karobar-backend.service
sudo systemctl daemon-reload
sudo systemctl enable karobar-backend.service
```

The unit runs the application as the user `karobar`, reads the environment file and binds to
`127.0.0.1:8001`. It is not started yet, the deploy script does that.

### Step 6: Caddy

The site block in `/etc/caddy/Caddyfile` proxies the domain to the backend:

```text
karobaros.duckdns.org {
	encode zstd gzip
	reverse_proxy 127.0.0.1:8001
}
```

Check the result and reload the server:

```bash
sudo caddy validate --config /etc/caddy/Caddyfile
sudo systemctl reload caddy
```

### Step 7: the deploy gate

```bash
sudo bash infra/vps/install-deploy-gate.sh
ssh-keygen -t ed25519 -N '' -C github-actions-deploy -f karobar-deploy.key
printf 'command="sudo -n -u karobar /usr/local/bin/karobar-deploy-gate",no-port-forwarding,no-agent-forwarding,no-x11-forwarding,no-pty %s\n' "$(cat karobar-deploy.key.pub)" >> ~/.ssh/authorized_keys
```

### Step 8: the repository configuration

```bash
gh variable set VPS_HOST -R AhmadSaeedZaidi/karobar-os -b paoffice.duckdns.org
gh variable set VPS_USER -R AhmadSaeedZaidi/karobar-os -b ubuntu
gh secret set VPS_SSH_KEY -R AhmadSaeedZaidi/karobar-os < karobar-deploy.key
printf '%s %s\n' paoffice.duckdns.org "$(cut -d' ' -f1,2 /etc/ssh/ssh_host_ed25519_key.pub)" | gh secret set VPS_KNOWN_HOSTS -R AhmadSaeedZaidi/karobar-os
```

The last line uses the host key of the server itself, which is more trustworthy than a scan.

### Step 9: the first deployment

Push to `main`, or start the workflow from the Actions tab. The deploy script clones the
repository into `/srv/karobar` when it is not there yet, so a new server needs nothing else.

## When something is wrong

| Symptom | Command |
| --- | --- |
| the service did not start | `journalctl -u karobar-backend.service -n 50` |
| the service is running but the page is empty | check that `backend/app/static/index.html` exists on the server |
| the API returns 404 | check that the bundle was built with `VITE_API_BASE_URL=/api/v1` |
| the page loads but the media is missing | check `S3_BUCKET`, `AWS_REGION` and the AWS credentials |
| the deployment is refused | `ssh -i karobar-deploy.key ubuntu@paoffice.duckdns.org` without input prints the reason |
| Caddy did not pick up the site | `caddy validate --config /etc/caddy/Caddyfile` and `systemctl reload caddy` |
