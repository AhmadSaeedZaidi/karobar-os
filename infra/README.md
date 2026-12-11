# Karobar OS infrastructure

The application is served from `https://paoffice.duckdns.org/karobar`. It runs on an existing
Oracle VPS behind Caddy, and AWS is used for one thing only: the S3 bucket that holds the media.

| Piece | Where it runs | Asset |
| --- | --- | --- |
| React frontend and FastAPI API | one uvicorn process on the VPS, bound to `127.0.0.1:8001` | `vps/` |
| Database | PostgreSQL 16 on the VPS, listening on `127.0.0.1:5432` | `vps/README.md` |
| Media files | Amazon S3, private bucket in `eu-north-1` | `aws/` |
| Container image | built on a workstation, used for local runs only | `Dockerfile` |

## The two folders

`vps/` holds everything that runs on the server: the systemd unit for the backend, the Caddy
snippet that publishes the app under `/karobar`, the deploy script and the step by step
deployment guide. Read `vps/README.md` first.

`aws/` holds the S3 provisioning kit: one script that creates the private media bucket, one
script that removes it again and the shared library they use. Read `aws/README.md` first.

## The port split

The domain root already belongs to another application that listens on `127.0.0.1:8000`. That
application is not touched by any of these files. Karobar listens on `127.0.0.1:8001` and Caddy
routes only the `/karobar` path to it, so both applications share the domain without either one
knowing about the other.

## The Dockerfile is for local use

The VPS does not run Docker. There is no container runtime on the server, the service manager
starts the virtualenv directly, and the deployment is a `git pull` followed by a `pip install`.

The image in `Dockerfile` exists so the backend can be run in a container on a workstation while
developing. It builds the backend only. The frontend is built on the workstation and copied into
`backend/app/static` before the image is built, exactly as it is before a deployment to the VPS.

```bash
cd frontend
npm ci
npm run build
cd ..
rm -rf backend/app/static
cp -a frontend/dist backend/app/static
docker build --file infra/Dockerfile --tag karobar-backend:latest .
docker run --rm --publish 8000:8000 --env-file backend/.env karobar-backend:latest
```

Docker reads the ignore file from the build context root, and the repository root has none. The
rules therefore live twice: in `infra/.dockerignore` and in `infra/Dockerfile.dockerignore`.
Docker prefers the second one when the build uses `--file infra/Dockerfile`, so the daemon never
receives `backend/.venv`, `node_modules` or a `.env` file.
