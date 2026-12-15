from typing import Annotated

from fastapi import APIRouter, Depends, UploadFile, status

from app.api.dependencies import CurrentSession, get_ingestion_service, get_settings
from app.api.schemas import DocumentResponse
from app.core.config import Settings
from app.services.ingestion import IngestionService

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=DocumentResponse)
async def upload_document(
    file: UploadFile,
    session: CurrentSession,
    ingestion: Annotated[IngestionService, Depends(get_ingestion_service)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> DocumentResponse:
    # Read at most limit+1 bytes so an oversized upload is detected without
    # pulling the whole file into memory.
    data = await file.read(settings.max_upload_bytes + 1)
    document = await ingestion.ingest(session.id, file.filename or "", data)
    return DocumentResponse.from_domain(document)


@router.get("", response_model=list[DocumentResponse])
async def list_documents(
    session: CurrentSession,
    ingestion: Annotated[IngestionService, Depends(get_ingestion_service)],
) -> list[DocumentResponse]:
    docs = await ingestion.list_documents(session.id)
    return [DocumentResponse.from_domain(d) for d in docs]


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: str,
    session: CurrentSession,
    ingestion: Annotated[IngestionService, Depends(get_ingestion_service)],
) -> None:
    await ingestion.delete_document(session.id, document_id)
