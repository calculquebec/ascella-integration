"""Minimal in-memory mock of selected Perceval Server API operations."""

from __future__ import annotations

import secrets
from itertools import count
from time import time
from typing import Annotated, Any
from uuid import uuid4

import uvicorn
from fastapi import FastAPI, HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field


class GenerateTokenRequest(BaseModel):
    """Represent a request to generate an authentication token.

    Attributes:
        label: Human-readable label for the token.
        duration: Optional lifetime of the token in seconds.
        priority: Optional token priority.
        user_id: Optional identifier of the user who owns the token.
    """

    label: str = Field(description="Label of the token")
    duration: int | None = Field(default=None, description="Duration in seconds")
    priority: int | None = Field(default=None, description="Priority of the token")
    user_id: int | None = Field(default=None, description="User ID of the token")


class GenerateTokenResponse(BaseModel):
    """Represent the generated authentication token.

    Attributes:
        duration: Requested lifetime of the token in seconds.
        token: Generated bearer token value.
        token_id: Integer identifier used to revoke the token.
    """

    duration: int | None = None
    token: str
    token_id: int


class DefaultResponse(BaseModel):
    """Represent a successful operation with a message.

    Attributes:
        message: Human-readable result of the operation.
    """

    message: str


class HealthResponse(BaseModel):
    """Represent the health of the mock server.

    Attributes:
        status: Static readiness status for container health checks.
    """

    status: str


class JobAvailabilityResponse(BaseModel):
    """Represent the number of occupied and permitted queue slots.

    Attributes:
        max_jobs_in_queue: Maximum number of jobs allowed in the queue.
        num_jobs_in_queue: Current number of jobs in the queue.
    """

    max_jobs_in_queue: int
    num_jobs_in_queue: int


class PlatformDetailsResponse(BaseModel):
    """Represent platform metadata consumed by Perceval.

    Attributes:
        id: Stable identifier of the mock platform.
        name: Name used to address the platform.
        description: Human-readable platform description.
        specs: Serialized Perceval platform capabilities.
        perfs: Optional platform performance metadata.
        status: Current availability of the platform.
        type: Platform type, either simulator or QPU.
    """

    id: str
    name: str
    description: str
    specs: dict[str, Any]
    perfs: dict[str, Any]
    status: str
    type: str


class CreateJobRequest(BaseModel):
    """Represent a Perceval job submission.

    Attributes:
        job_name: Optional human-readable job name.
        max_duration: Optional maximum duration in seconds.
        payload: Arbitrary serialized Perceval job payload.
        pcvl_version: Optional Perceval client version.
        platform_id: Optional target platform identifier.
        platform_name: Optional target platform name.
        process_id: Optional client process identifier.
    """

    job_name: str | None = None
    max_duration: int | None = None
    payload: dict[str, Any] | None = None
    pcvl_version: str | None = None
    platform_id: str | None = None
    platform_name: str | None = None
    process_id: str | None = None


class CreateJobResponse(BaseModel):
    """Represent the identifier assigned to a submitted job.

    Attributes:
        job_id: Unique identifier assigned to the job.
    """

    job_id: str


class JobStatusResponse(BaseModel):
    """Represent the current state and timing details of a Perceval job.

    Attributes:
        creation_datetime: Unix timestamp at which the job was created.
        duration: Completed job duration in seconds.
        failure_code: Optional machine-readable failure code.
        intermediate_results: Optional intermediate result data.
        last_intermediate_results: Optional most recent intermediate result data.
        msg: Optional general status message.
        progress: Completion value between zero and one.
        progress_message: Optional progress description.
        shots: Optional number of shots processed by the job.
        start_time: Unix timestamp at which the job started.
        status: Perceval Server job status.
        status_message: Optional terminal status description.
    """

    creation_datetime: float | None = None
    duration: int | None = None
    failure_code: str | None = None
    intermediate_results: dict[str, Any] | None = None
    last_intermediate_results: dict[str, Any] | None = None
    msg: str | None = None
    progress: float | None = None
    progress_message: str | None = None
    shots: int | None = None
    start_time: float | None = None
    status: str | None = None
    status_message: str | None = None


class JobResultResponse(BaseModel):
    """Represent a completed Perceval job result.

    Attributes:
        duration: Completed job duration in seconds.
        intermediate_results: Optional serialized intermediate results.
        job_id: Identifier of the completed job.
        results: JSON string containing serialized Perceval result data.
        results_type: Perceval command that produced the result.
        shots: Number of shots represented by the result.
    """

    duration: int
    intermediate_results: list[str] | None = None
    job_id: str
    results: str
    results_type: str
    shots: int


app: FastAPI = FastAPI(
    title="Perceval Server Mock",
    version="1.0.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

_bearer_scheme = HTTPBearer(auto_error=False)
_tokens: dict[int, str] = {}
_jobs: dict[str, float] = {}
_token_ids = count(1)
_SERIALIZED_ASCELLA_ARCHITECTURE = (
    ":PCVL:Experiment:ChY6UENWTDpCYXNpY1N0YXRlOnwxLDE+EgpFeHBlcmltZW50"
    "IhE6UENWTDpQb3N0U2VsZWN0OkACSjsQAmI3EgkJGC1EVPsh+T8aCQkAAAAAAAAA"
    "ACIJCQAAAAAAAAAAKgkJAAAAAAAAAAAyCQkAAAAAAAAAAFD///9/"
)
_SERIALIZED_SAMPLE_COUNT_RESULT = (
    '{"results":":PCVL:zip:eJyzCnAO87FyCnbOL80rsaquMdQxtLM1NDCoBQBkcQeQ",'
    '"physical_perf":1.0,"logical_perf":1.0}'
)
_PLATFORM_SPECS: dict[str, Any] = {
    "architecture": _SERIALIZED_ASCELLA_ARCHITECTURE,
    "available_commands": ["sample_count"],
    "constraints": {
        "max_mode_count": 2,
        "max_photon_count": 2,
    },
    "min_client_version": "1.3.0",
    "pcvl_version": "1.3.0",
}
_PLATFORM_DEFINITIONS: dict[str, tuple[str, str, str]] = {
    "sim:ascella": (
        "00000000-0000-0000-0000-000000000001",
        "Mock Ascella simulator",
        "simulator",
    ),
    "qpu:ascella": (
        "00000000-0000-0000-0000-000000000002",
        "Mock Ascella QPU",
        "qpu",
    ),
}


async def _require_bearer(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Security(_bearer_scheme),
    ],
) -> str:
    """Validate that a request contains a non-empty Bearer credential."""
    if credentials is None or not credentials.credentials.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A non-empty Bearer token is required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return credentials.credentials


@app.get("/health", response_model=HealthResponse)
async def get_health() -> HealthResponse:
    """Report that the mock server is ready to accept requests."""
    return HealthResponse(status="ok")


@app.post("/api/auth/tokens", response_model=GenerateTokenResponse)
async def create_token(
    request: GenerateTokenRequest,
    _bearer_token: Annotated[str, Security(_require_bearer)],
) -> GenerateTokenResponse:
    """Generate and retain a mock authentication token.

    Args:
        request: Token attributes supplied by the caller.
        _bearer_token: Validated administrative Bearer credential.

    Returns:
        The generated token, its identifier, and requested duration.
    """
    token_id = next(_token_ids)
    token = f"_T_{secrets.token_urlsafe(24)}"
    _tokens[token_id] = token
    return GenerateTokenResponse(
        duration=request.duration,
        token=token,
        token_id=token_id,
    )


@app.delete("/api/auth/tokens/{token_id}", response_model=DefaultResponse)
async def delete_token(
    token_id: int,
    _bearer_token: Annotated[str, Security(_require_bearer)],
) -> DefaultResponse:
    """Revoke a previously generated mock token.

    Args:
        token_id: Integer identifier returned when the token was generated.
        _bearer_token: Validated administrative Bearer credential.

    Returns:
        A successful operation message.

    Raises:
        HTTPException: If the token identifier is unknown or already revoked.
    """
    if _tokens.pop(token_id, None) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid token id",
        )
    return DefaultResponse(message="ok")


@app.get(
    "/api/jobs/availability/",
    response_model=JobAvailabilityResponse,
    include_in_schema=False,
)
@app.get("/api/jobs/availability", response_model=JobAvailabilityResponse)
async def get_job_availability(
    _bearer_token: Annotated[str, Security(_require_bearer)],
) -> JobAvailabilityResponse:
    """Report one immediately available mock queue slot.

    Args:
        _bearer_token: Validated Bearer credential.

    Returns:
        Fixed queue limits that yield one available slot to Perceval.
    """
    return JobAvailabilityResponse(max_jobs_in_queue=1, num_jobs_in_queue=0)


@app.get(
    "/api/platform/{platform_name}",
    response_model=PlatformDetailsResponse,
    deprecated=True,
)
@app.get(
    "/api/platforms/{platform_name}/processor",
    response_model=PlatformDetailsResponse,
)
async def get_platform_details(
    platform_name: str,
    _bearer_token: Annotated[str, Security(_require_bearer)],
) -> PlatformDetailsResponse:
    """Return static Perceval metadata for a supported Ascella platform.

    Args:
        platform_name: URL-decoded platform name requested by Perceval.
        _bearer_token: Validated Bearer credential.

    Returns:
        Metadata sufficient to construct a Perceval communication layer.

    Raises:
        HTTPException: If the requested platform name is unsupported.
    """
    platform = _PLATFORM_DEFINITIONS.get(platform_name)
    if platform is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Platform not found",
        )

    platform_id, description, platform_type = platform
    return PlatformDetailsResponse(
        id=platform_id,
        name=platform_name,
        description=description,
        specs=_PLATFORM_SPECS,
        perfs={},
        status="available",
        type=platform_type,
    )


@app.post("/api/job", response_model=CreateJobResponse)
async def create_job(
    request: CreateJobRequest,
    _bearer_token: Annotated[str, Security(_require_bearer)],
) -> CreateJobResponse:
    """Accept a mock Perceval job for immediate completion.

    Args:
        request: Perceval job metadata and serialized payload.
        _bearer_token: Validated Bearer credential.

    Returns:
        The unique identifier assigned to the job.
    """
    del request
    job_id = str(uuid4())
    _jobs[job_id] = time()
    return CreateJobResponse(job_id=job_id)


@app.get("/api/job/status/{job_id}", response_model=JobStatusResponse)
async def get_job_status(
    job_id: str,
    _bearer_token: Annotated[str, Security(_require_bearer)],
) -> JobStatusResponse:
    """Return immediate successful completion for a known mock job.

    Args:
        job_id: Identifier returned by the job creation endpoint.
        _bearer_token: Validated Bearer credential.

    Returns:
        A completed Perceval job status with terminal progress.

    Raises:
        HTTPException: If the job identifier is unknown.
    """
    creation_datetime = _jobs.get(job_id)
    if creation_datetime is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )

    return JobStatusResponse(
        creation_datetime=creation_datetime,
        duration=0,
        progress=1.0,
        start_time=creation_datetime,
        status="completed",
    )


@app.get(
    "/api/job/result/{job_id}",
    response_model=JobResultResponse,
    deprecated=True,
)
@app.get(
    "/api/jobs/{job_id}/result",
    response_model=JobResultResponse,
)
async def get_job_result(
    job_id: str,
    _bearer_token: Annotated[str, Security(_require_bearer)],
) -> JobResultResponse:
    """Return a deterministic serialized result for a known mock job.

    Args:
        job_id: Identifier returned by the job creation endpoint.
        _bearer_token: Validated Bearer credential.

    Returns:
        A serialized sample-count result for the completed job.

    Raises:
        HTTPException: If the job identifier is unknown.
    """
    if job_id not in _jobs:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )

    return JobResultResponse(
        duration=0,
        job_id=job_id,
        results=_SERIALIZED_SAMPLE_COUNT_RESULT,
        results_type="sample_count",
        shots=100,
    )


def main() -> None:
    """Run the mock server on the reference API's localhost port."""
    uvicorn.run(app, host="127.0.0.1", port=5001)


if __name__ == "__main__":
    main()
