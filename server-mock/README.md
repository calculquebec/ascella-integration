# Perceval Server Mock

This directory contains an in-memory FastAPI mock of the Perceval Server
operations needed by the Ascella integration. The container listens on port
`5001` and accepts any non-empty Bearer token on authenticated routes.

## Build and run with Docker

From the repository root, build the image:

```shell
docker build --tag ascella-server-mock:local ./server-mock
```

Start the server and publish it on `localhost:5001`:

```shell
docker run --rm --name ascella-server-mock --publish 5001:5001 ascella-server-mock:local
```

The container runs as a non-root user and reports its health through
`GET /health`. In another terminal, verify that it is ready:

```shell
curl http://localhost:5001/health
docker inspect --format '{{.State.Health.Status}}' ascella-server-mock
```

Exercise an authenticated endpoint with any non-empty Bearer token:

```shell
curl --header "Authorization: Bearer integration-test" http://localhost:5001/api/jobs/availability
```

Stop the foreground container with `Ctrl+C`. Tokens and jobs are held only in
process memory, so all mock state is reset whenever the container restarts.

## Run tests locally

Install the locked development dependencies and run the test suite with UV:

```shell
uv sync --dev
uv run pytest -q
```
