# Docker deployment — FastAPI POC

The FastAPI POC is selected as the deployable service because it exposes a small, typed API and provides OpenAPI documentation automatically.

## Local Docker run

From the repository root:

```bash
docker compose up --build
```

Verify:

- Health check: `http://localhost:8000/health`
- API docs: `http://localhost:8000/docs`
- Root: `http://localhost:8000/`

Test the text analyzer endpoint:

```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"text":"Python APIs make integrations easier. FastAPI validates input."}'
```

## Build and run without Compose

```bash
docker build -f deploy/fastapi/Dockerfile -t python-engineering-fastapi .
docker run --rm -p 8000:8000 python-engineering-fastapi
```

## Deployment notes

- The container uses a slim Python 3.14 base image, runs as a non-root user, and exposes port 8000.
- The example is intended for local demonstration. For production, configure secrets via the platform secret manager, terminate TLS at a trusted ingress/proxy, add authentication and rate limiting as required, pin and scan the final image, and configure health monitoring and structured log collection.
- The sample Django project is a local POC and intentionally uses a development-only secret key. Do not deploy it publicly without changing settings and following Django's deployment checklist.
