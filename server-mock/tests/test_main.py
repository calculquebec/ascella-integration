"""Endpoint tests for the in-memory Perceval Server mock."""

import json
from collections.abc import Iterator
from threading import Thread
from time import monotonic, sleep
from uuid import UUID

import pytest
import uvicorn
import perceval as pcvl
from fastapi.testclient import TestClient
from perceval.providers.quandela.quandela_communication_layer import (
    QuandelaCommunicationLayer,
)
from perceval.providers.quandela.remote_config import RemoteConfig
from perceval.serialization import deserialize

import main as mock_server


AUTH_HEADERS: dict[str, str] = {"Authorization": "Bearer integration-test"}


@pytest.fixture(autouse=True)
def reset_mock_state() -> Iterator[None]:
    """Clear process-local mock records before and after each test."""
    mock_server._tokens.clear()
    mock_server._jobs.clear()
    yield
    mock_server._tokens.clear()
    mock_server._jobs.clear()


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Provide a test client bound to the mock ASGI application."""
    with TestClient(mock_server.app) as test_client:
        yield test_client


@pytest.fixture(scope="module")
def live_server_url() -> Iterator[str]:
    """Run the mock on a dynamically allocated local port."""
    config = uvicorn.Config(
        mock_server.app,
        host="127.0.0.1",
        port=0,
        lifespan="off",
        log_config=None,
        access_log=False,
    )
    server = uvicorn.Server(config)
    server_socket = config.bind_socket()
    port = server_socket.getsockname()[1]
    server_thread = Thread(
        target=server.run,
        kwargs={"sockets": [server_socket]},
        daemon=True,
    )
    server_thread.start()

    deadline = monotonic() + 5
    while not server.started:
        if not server_thread.is_alive():
            raise RuntimeError("The test server stopped during startup")
        if monotonic() >= deadline:
            server.should_exit = True
            server_thread.join(timeout=5)
            raise RuntimeError("Timed out while starting the test server")
        sleep(0.01)

    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.should_exit = True
        server_thread.join(timeout=5)
        if server_thread.is_alive():
            raise RuntimeError("Timed out while stopping the test server")


@pytest.mark.parametrize(
    ("method", "path", "json_body"),
    [
        ("POST", "/api/auth/tokens", {"label": "test"}),
        ("DELETE", "/api/auth/tokens/1", None),
        ("GET", "/api/jobs/availability", None),
        ("GET", "/api/platforms/sim%3Aascella/processor", None),
        ("GET", "/api/platform/sim%3Aascella", None),
        ("POST", "/api/job", {}),
        ("GET", "/api/job/status/unknown", None),
        ("GET", "/api/job/result/unknown", None),
        ("GET", "/api/jobs/unknown/result", None),
    ],
)
def test_endpoints_require_bearer_authentication(
    client: TestClient,
    method: str,
    path: str,
    json_body: dict[str, object] | None,
) -> None:
    """Reject unauthenticated requests to every supported operation."""
    response = client.request(method, path, json=json_body)

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_malformed_authentication_and_token_validation(client: TestClient) -> None:
    """Reject a non-Bearer scheme and a token request without its label."""
    malformed_auth = client.get(
        "/api/jobs/availability",
        headers={"Authorization": "Basic invalid"},
    )
    invalid_request = client.post(
        "/api/auth/tokens",
        headers=AUTH_HEADERS,
        json={"duration": 3600},
    )

    assert malformed_auth.status_code == 401
    assert invalid_request.status_code == 422


def test_health_does_not_require_authentication(client: TestClient) -> None:
    """Expose a stable readiness response for container health checks."""
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_token_creation_and_revocation(client: TestClient) -> None:
    """Create a token, revoke it, and reject a second revocation."""
    created = client.post(
        "/api/auth/tokens",
        headers=AUTH_HEADERS,
        json={"duration": 3600, "label": "pytest"},
    )

    assert created.status_code == 200
    token = created.json()
    assert token["duration"] == 3600
    assert token["token"].startswith("_T_")
    assert isinstance(token["token_id"], int)

    deleted = client.delete(
        f"/api/auth/tokens/{token['token_id']}",
        headers=AUTH_HEADERS,
    )
    deleted_again = client.delete(
        f"/api/auth/tokens/{token['token_id']}",
        headers=AUTH_HEADERS,
    )

    assert deleted.status_code == 200
    assert deleted.json() == {"message": "ok"}
    assert deleted_again.status_code == 404


@pytest.mark.parametrize(
    "path",
    ["/api/jobs/availability", "/api/jobs/availability/"],
)
def test_job_availability(client: TestClient, path: str) -> None:
    """Report one available queue slot for both supported URL forms."""
    response = client.get(path, headers=AUTH_HEADERS)

    assert response.status_code == 200
    assert response.json() == {
        "max_jobs_in_queue": 1,
        "num_jobs_in_queue": 0,
    }


@pytest.mark.parametrize(
    ("platform_name", "expected_type", "expected_id"),
    [
        (
            "sim:ascella",
            "simulator",
            "00000000-0000-0000-0000-000000000001",
        ),
        (
            "qpu:ascella",
            "qpu",
            "00000000-0000-0000-0000-000000000002",
        ),
    ],
)
@pytest.mark.parametrize(
    "path_template",
    [
        "/api/platforms/{platform_name}/processor",
        "/api/platform/{platform_name}",
    ],
)
def test_platform_details(
    client: TestClient,
    platform_name: str,
    expected_type: str,
    expected_id: str,
    path_template: str,
) -> None:
    """Expose Perceval-compatible metadata through both platform routes."""
    encoded_name = platform_name.replace(":", "%3A")
    response = client.get(
        path_template.format(platform_name=encoded_name),
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200
    platform = response.json()
    assert platform["id"] == expected_id
    assert platform["name"] == platform_name
    assert platform["status"] == "available"
    assert platform["type"] == expected_type
    assert platform["perfs"] == {}
    assert platform["specs"]["architecture"].startswith(":PCVL:Experiment:")
    assert platform["specs"]["available_commands"] == ["sample_count"]
    assert platform["specs"]["constraints"] == {
        "max_mode_count": 2,
        "max_photon_count": 2,
    }


@pytest.mark.parametrize(
    "path",
    [
        "/api/platforms/unknown/processor",
        "/api/platform/unknown",
    ],
)
def test_unknown_platform(client: TestClient, path: str) -> None:
    """Reject platform names outside the two supported Ascella aliases."""
    response = client.get(path, headers=AUTH_HEADERS)

    assert response.status_code == 404


@pytest.mark.parametrize(
    ("platform_name", "expected_type"),
    [
        ("sim:ascella", "SIMULATOR"),
        ("qpu:ascella", "PHYSICAL"),
    ],
)
def test_quandela_communication_layer_instantiation(
    live_server_url: str,
    monkeypatch: pytest.MonkeyPatch,
    platform_name: str,
    expected_type: str,
) -> None:
    """Construct the real Perceval client using its environment token path."""
    monkeypatch.setenv("PCVL_CLOUD_TOKEN", "integration-test")
    RemoteConfig.clear_cache()

    try:
        communication_layer = QuandelaCommunicationLayer(
            platform_name,
            url=live_server_url,
        )
        specs = communication_layer.get_specs()

        assert specs.architecture is not None
        assert specs.architecture.m == 2
        assert specs.type.name == expected_type
        assert {
            command.name for command in communication_layer.get_commands()
        } >= {"probs", "sample_count", "samples"}
        assert communication_layer.get_remote_status() == "available"
        assert communication_layer.get_performances() == {}
    finally:
        RemoteConfig.clear_cache()


def test_remote_execution_result(
    live_server_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Complete a real remote execution through result deserialization."""
    monkeypatch.setenv("PCVL_CLOUD_TOKEN", "integration-test")
    RemoteConfig.clear_cache()

    try:
        communication_layer = QuandelaCommunicationLayer(
            "sim:ascella",
            url=live_server_url,
        )
        computer = pcvl.RemoteComputer(communication_layer)
        experiment = pcvl.Experiment(pcvl.BS())
        experiment.with_input(pcvl.BasicState([1, 1]))
        experiment.min_detected_photons_filter(1)
        execution = pcvl.ExecutionFactory(
            computer,
            experiment,
            max_shots_per_call=100,
        ).sample_count

        execution.execute_async(max_samples=100)
        assert execution.is_complete

        result = execution.get_results()
        assert isinstance(result["results"], pcvl.BSCount)
        assert result["results"][pcvl.BasicState([1, 1])] == 100
        assert result["physical_perf"] == 1.0
        assert result["logical_perf"] == 1.0
        assert result["global_perf"] == 1.0
    finally:
        RemoteConfig.clear_cache()


def test_job_submission_and_status(client: TestClient) -> None:
    """Submit a representative job and observe immediate completion."""
    created = client.post(
        "/api/job",
        headers=AUTH_HEADERS,
        json={
            "job_name": "pytest-job",
            "platform_name": "sim:ascella",
            "pcvl_version": "1.3.0",
            "payload": {
                "command": "sample_count",
                "max_samples": 100,
                "nested": {"accepted": True},
            },
        },
    )

    assert created.status_code == 200
    job_id = created.json()["job_id"]
    assert str(UUID(job_id)) == job_id

    response = client.get(
        f"/api/job/status/{job_id}",
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200
    job_status = response.json()
    assert job_status["status"] == "completed"
    assert job_status["progress"] == 1.0
    assert job_status["duration"] == 0
    assert isinstance(job_status["creation_datetime"], float)
    assert job_status["start_time"] == job_status["creation_datetime"]


def test_job_result_retrieval(client: TestClient) -> None:
    """Return a deserializable sample-count result through both routes."""
    created = client.post(
        "/api/job",
        headers=AUTH_HEADERS,
        json={"payload": {"command": "sample_count", "max_samples": 100}},
    )
    job_id = created.json()["job_id"]

    for path in (
        f"/api/job/result/{job_id}",
        f"/api/jobs/{job_id}/result",
    ):
        response = client.get(path, headers=AUTH_HEADERS)

        assert response.status_code == 200
        job_result = response.json()
        assert job_result["job_id"] == job_id
        assert job_result["duration"] == 0
        assert job_result["results_type"] == "sample_count"
        assert job_result["shots"] == 100

        result = deserialize(json.loads(job_result["results"]), strict=False)
        assert isinstance(result["results"], pcvl.BSCount)
        assert result["results"][pcvl.BasicState([1, 1])] == 100
        assert result["physical_perf"] == 1.0
        assert result["logical_perf"] == 1.0


def test_unknown_and_disabled_routes(client: TestClient) -> None:
    """Return not found for unknown jobs and disabled documentation."""
    unknown_job = client.get(
        "/api/job/status/unknown",
        headers=AUTH_HEADERS,
    )
    unknown_legacy_result = client.get(
        "/api/job/result/unknown",
        headers=AUTH_HEADERS,
    )
    unknown_modern_result = client.get(
        "/api/jobs/unknown/result",
        headers=AUTH_HEADERS,
    )
    disabled_openapi = client.get("/openapi.json")

    assert unknown_job.status_code == 404
    assert unknown_legacy_result.status_code == 404
    assert unknown_modern_result.status_code == 404
    assert disabled_openapi.status_code == 404
