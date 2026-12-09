import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.repositories import set_repository_container
from app.repositories.in_memory import InMemoryRepositoryContainer
from app.services.incident_service import IncidentService


@pytest.fixture
async def test_repo():
    """
    Provides a clean, isolated in-memory repository populated with synthetic seed data.
    """
    repo = InMemoryRepositoryContainer()
    set_repository_container(repo)
    service = IncidentService(repo)
    await service.seed_data_if_empty()
    return repo


@pytest.fixture
async def client(test_repo):
    """
    Async HTTP test client.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac
