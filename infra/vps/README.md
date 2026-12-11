# Karobar OS on the VPS

The application is served from `https://paoffice.duckdns.org/karobar`. It runs as one uvicorn
process on this server, behind Caddy, next to an unrelated application that already owns the
domain root.

## What runs where

| Piece | Where | Detail |
| --- | --- | --- |
| FastAPI and the React bundle | `127.0.0.1:8001` | one uvicorn worker, started by systemd |
| Caddy | the public entry point | routes `/karobar` to port 8001, everything else stays where it is |
| PostgreSQL 16 | `127.0.0.1:5432` | holds the multi-tenant tables |
| Media files | Amazon S3, `eu-north-1` | private bucket, reached by the backend with its own credentials |

The server has 954 MB of RAM and Python 3.12. One worker keeps the process inside that budget.
There is no Node on the server, so the frontend is built on a workstation and copied over.

## The path prefix

Caddy strips `/karobar` before the request reaches the application, so FastAPI sees the API under
`/api/v1` and the bundle under `/` exactly as it does in local development. The browser still
asks for `/karobar`, which means the frontend must be built with the prefix:

```bash
VITE_BASE_PATH=/karobar VITE_API_BASE_URL=/karobar/api/v1 npm run build
```

`VITE_BASE_PATH` is the base of the asset URLs and the basename of the router. It has no trailing
slash, because the router would then stop matching the deeper paths such as `/karobar/app`.
`VITE_API_BASE_URL` is the prefix of every API call, and it has to carry `/karobar` as well, or
the browser would send the API calls to the application that owns the domain root.

## The layout on the server

| Path | Content |
| --- | --- |
| `/srv/karobar` | the git checkout |
| `/srv/karobar/backend/.venv` | the virtualenv with the pinned requirements |
| `/srv/karobar/backend/app/static` | the frontend build that is served |
| `/srv/karobar/deploy/static.tar.gz` | the frontend build that was transferred, optional |
| `/etc/karobar/karobar.env` | the environment of the service, with every secret |
| `/etc/caddy/karobar.caddy` | the Caddy fragment for the `/karobar` path |

## Step 1: the user and the directories

```bash
sudo useradd --system --create-home --home-dir /home/karobar --shell /usr/sbin/nologin karobar
sudo mkdir -p /srv/karobar /srv/karobar/deploy /etc/karobar
sudo chown karobar:karobar /srv/karobar
```

## Step 2: the database

PostgreSQL 16 already runs on this server and listens on `127.0.0.1:5432`. Create the role and
the database for the application:

```bash
sudo -u postgres psql -c "CREATE ROLE karobar WITH LOGIN PASSWORD 'replace-with-a-strong-password'"
sudo -u postgres psql -c "CREATE DATABASE karobar OWNER karobar"
```

The connection URL for the application is
`postgresql+psycopg://karobar:replace-with-a-strong-password@127.0.0.1:5432/karobar`. The
`+psycopg` part selects the driver that `backend/requirements.txt` installs. The default
`postgresql://` form also works, the explicit form is easier to read.

## Step 3: the media bucket

Create the bucket with the kit in `infra/aws` and give the application a user that may only read
and write in that one bucket. Both steps are described in `infra/aws/README.md`. Put the keys of
that user into the environment file of the next step.

## Step 4: the environment file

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
PUBLIC_BASE_URL=https://paoffice.duckdns.org/karobar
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
it signs the session cookie, so it must not change between deployments.

## Step 5: the systemd unit

```bash
sudo cp infra/vps/karobar-backend.service /etc/systemd/system/karobar-backend.service
sudo systemctl daemon-reload
sudo systemctl enable karobar-backend.service
```

The unit runs the application as the user `karobar`, reads the environment file and binds to
`127.0.0.1:8001`. It is not started yet, the deploy script does that.

## Step 6: the Caddy fragment

Copy the fragment and import it inside the existing site block:

```bash
sudo cp infra/vps/Caddyfile.karobar /etc/caddy/karobar.caddy
```

The site block in `/etc/caddy/Caddyfile` keeps its own reverse proxy and gains one line:

```
paoffice.duckdns.org {
	import /etc/caddy/karobar.caddy

	reverse_proxy 127.0.0.1:8000
}
```

The line `reverse_proxy 127.0.0.1:8000` is the application that owns the domain root and it is
not changed by this fragment. The fragment only adds the `/karobar` path, sends
`/karobar` to `/karobar/` with a permanent redirect and proxies everything below `/karobar`
to the backend on port 8001 with the prefix stripped.

Check the result and reload the server:

```bash
sudo caddy validate --config /etc/caddy/Caddyfile
sudo systemctl reload caddy
```

If the existing site block already groups its handlers in `handle` blocks, put the fragment
inside a `route` block instead, because `route` keeps the order of its handlers:

```
paoffice.duckdns.org {
	route {
		import /etc/caddy/karobar.caddy
	}

	reverse_proxy 127.0.0.1:8000
}
```

## Step 7: build the frontend on a workstation

The server has no Node, so the bundle is built on a machine that has it and is copied over.

```bash
cd frontend
npm ci
VITE_BASE_PATH=/karobar VITE_API_BASE_URL=/karobar/api/v1 npm run build
cd ..
rm -rf backend/app/static
mkdir -p backend/app/static
cp -a frontend/dist/. backend/app/static/
tar -czf static.tar.gz -C backend/app/static .
scp static.tar.gz deploy@paoffice.duckdns.org:/srv/karobar/deploy/static.tar.gz
```

On Windows PowerShell the two build variables are set with
`$env:VITE_BASE_PATH='/karobar'` and `$env:VITE_API_BASE_URL='/karobar/api/v1'` before
`npm run build`.

The archive is optional. When it is missing, the deploy script keeps the build that is already in
`backend/app/static`. The directory is ignored by git, which is why the bundle travels as an
archive and not as part of the repository.

## Step 8: deploy

Copy the deploy script to the server and run it:

```bash
scp infra/vps/deploy.sh deploy@paoffice.duckdns.org:/srv/karobar/deploy.sh
ssh deploy@paoffice.duckdns.org 'sudo bash /srv/karobar/deploy.sh'
```

The script clones the repository into `/srv/karobar` when it is not there yet, pulls the branch,
installs the frontend build from the archive, creates the virtualenv, installs
`backend/requirements.txt`, creates the database tables and restarts the service. It then waits
for the health endpoint and prints the result.

The first run needs the repository to be reachable from the server. The public repository works
without a key. A private fork is pulled with the credentials of the account that runs the
command.

## Step 9: check

```bash
curl -fsS http://127.0.0.1:8001/api/v1/health
curl -fsS https://paoffice.duckdns.org/karobar/api/v1/health
curl -fsSI https://paoffice.duckdns.org/karobar/
```

The first call talks to the process directly, the second goes through Caddy and the third returns
the bundle. The application on the domain root must answer as it did before:

```bash
curl -fsSI https://paoffice.duckdns.org/
```

## Updating a running deployment

Build the frontend again with the same variables, copy the archive and run the deploy script
again. It is safe to run as often as needed.

## When something is wrong

| Symptom | Command |
| --- | --- |
| the service did not start | `journalctl -u karobar-backend.service -n 50` |
| the service is running but the page is empty | check that `backend/app/static/index.html` exists on the server |
| the API returns 404 | check that the bundle was built with `VITE_API_BASE_URL=/karobar/api/v1` |
| the page loads but the media is missing | check `S3_BUCKET`, `AWS_REGION` and the AWS credentials |
| Caddy did not pick up the fragment | `caddy validate --config /etc/caddy/Caddyfile` and `systemctl reload caddy` |
