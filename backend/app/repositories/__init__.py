from typing import Optional
from app.repositories.interfaces import IRepositoryContainer
from app.repositories.in_memory import InMemoryRepositoryContainer
from app.repositories.mongo import MongoRepositoryContainer
from app.core.config import settings
from app.core.logging import logger

_repository_container: Optional[IRepositoryContainer] = None


async def get_repository_container() -> IRepositoryContainer:
    global _repository_container
    if _repository_container is None:
        if settings.MONGODB_URI:
            try:
                logger.info(f"Connecting to MongoDB at {settings.MONGODB_URI.split('@')[-1]}...")
                container = MongoRepositoryContainer(settings.MONGODB_URI, settings.MONGODB_DATABASE)
                health = await container.check_health()
                if health.get("connected"):
                    logger.info("Successfully connected to MongoDB Atlas!")
                    _repository_container = container
                    return _repository_container
                else:
                    logger.warning(f"MongoDB ping failed: {health.get('error')}. Falling back to InMemory storage.")
            except Exception as e:
                logger.warning(f"Failed to initialize MongoDB: {e}. Falling back to InMemory storage.")
        
        logger.info("Using high-performance In-Memory Repository Container.")
        _repository_container = InMemoryRepositoryContainer()
        
    return _repository_container


def set_repository_container(container: IRepositoryContainer):
    global _repository_container
    _repository_container = container
