from typing import List, Dict, Any, Literal
from fastapi import APIRouter, Depends, Query, status
from app.repositories import get_repository_container
from app.repositories.interfaces import IRepositoryContainer
from app.services.dataset_service import DatasetService
from app.schemas.dataset_schema import (
    DatasetRecord,
    DatasetIngestRequest,
    DatasetAnalysisReport,
    SampleDatasetInfo,
)

router = APIRouter()


@router.get("/datasets", response_model=List[DatasetRecord])
async def list_datasets(
    repo: IRepositoryContainer = Depends(get_repository_container)
):
    """List all registered datasets (built-in seed, sample, and user-uploaded datasets)."""
    service = DatasetService(repo)
    return await service.list_datasets()


@router.get("/datasets/samples", response_model=List[SampleDatasetInfo])
async def list_sample_datasets(
    repo: IRepositoryContainer = Depends(get_repository_container)
):
    """List curated operational sample datasets ready for 1-click loading and analysis."""
    service = DatasetService(repo)
    return service.list_sample_datasets()


@router.post("/datasets/samples/{sample_id}/load", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
async def load_sample_dataset(
    sample_id: str,
    mode: Literal["merge", "replace"] = Query("replace", description="Replace active pool or merge into it"),
    repo: IRepositoryContainer = Depends(get_repository_container)
):
    """Load a built-in sample dataset and immediately return its analysis report."""
    service = DatasetService(repo)
    dataset, analysis = await service.load_sample_dataset(sample_id, mode=mode)
    return {"dataset": dataset, "analysis": analysis}


@router.post("/datasets/ingest", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
async def ingest_dataset(
    request: DatasetIngestRequest,
    repo: IRepositoryContainer = Depends(get_repository_container)
):
    """Ingest a CSV, JSON, or JSONL dataset of incidents/alerts and return its problem analysis."""
    service = DatasetService(repo)
    dataset, analysis = await service.ingest_dataset(request)
    return {"dataset": dataset, "analysis": analysis}


@router.get("/datasets/{dataset_id}", response_model=Dict[str, Any])
async def get_dataset(
    dataset_id: str,
    repo: IRepositoryContainer = Depends(get_repository_container)
):
    """Get metadata and records belonging to a specific dataset."""
    service = DatasetService(repo)
    return await service.get_dataset_records(dataset_id)


@router.get("/datasets/{dataset_id}/analysis", response_model=DatasetAnalysisReport)
async def analyze_dataset(
    dataset_id: str,
    repo: IRepositoryContainer = Depends(get_repository_container)
):
    """Compute cross-incident metrics, anomalies, health score, and ranked problems for a dataset."""
    service = DatasetService(repo)
    return await service.analyze_dataset(dataset_id)


@router.get("/datasets/{dataset_id}/export", response_model=Dict[str, Any])
async def export_dataset(
    dataset_id: str,
    repo: IRepositoryContainer = Depends(get_repository_container)
):
    """Export dataset records alongside its full problem analysis report."""
    service = DatasetService(repo)
    records = await service.get_dataset_records(dataset_id)
    analysis = await service.analyze_dataset(dataset_id)
    return {
        "dataset": records["dataset"],
        "analysis": analysis,
        "incidents": records["incidents"],
        "alerts": records["alerts"],
    }


@router.delete("/datasets/{dataset_id}", response_model=Dict[str, Any])
async def delete_dataset(
    dataset_id: str,
    repo: IRepositoryContainer = Depends(get_repository_container)
):
    """Delete a user-uploaded or sample dataset record."""
    service = DatasetService(repo)
    return await service.delete_dataset(dataset_id)
