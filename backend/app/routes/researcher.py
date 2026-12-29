import os
import tempfile
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, field_validator

from app.auth import verificar_admin
from app.security import rate_limit_comparar
from app.services.gemini import compara_linha_pesquisa
from app.services.researcher import (
    atualizar_professor,
    criar_professor,
    deletar_professor,
    get_professor_by_id,
    listar_professores,
)

router = APIRouter(prefix="/professores", tags=["professores"])

MAX_SIZE_MB = 20
MAX_SIZE_BYTES = MAX_SIZE_MB * 1024 * 1024
CHUNK_SIZE = 65536


class CompararRequest(BaseModel):
    linha_pesquisa: str = Field(..., min_length=3, max_length=500)

    @field_validator("linha_pesquisa")
    @classmethod
    def strip_and_validate(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("campo 'linha_pesquisa' deve ter pelo menos 3 caracteres")
        return cleaned


async def _salvar_pdf_temp(pdf: UploadFile) -> str:
    if pdf.content_type != "application/pdf":
        raise HTTPException(400, "Arquivo deve ser um PDF")

    tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
    tmp_path = tmp.name
    total_bytes = 0
    header_checked = False

    try:
        while True:
            chunk = await pdf.read(CHUNK_SIZE)
            if not chunk:
                break
            if not header_checked:
                header_checked = True
                if not chunk.startswith(b"%PDF-"):
                    raise HTTPException(400, "Conteúdo do arquivo não é um PDF válido")
            total_bytes += len(chunk)
            if total_bytes > MAX_SIZE_BYTES:
                raise HTTPException(413, f"Arquivo excede {MAX_SIZE_MB}MB")
            tmp.write(chunk)

        if total_bytes == 0:
            raise HTTPException(400, "Arquivo PDF vazio")

        tmp.close()
        return tmp_path
    except Exception:
        tmp.close()
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


@router.get("")
def get_professores():
    return listar_professores()


@router.get("/admin/verify", dependencies=[Depends(verificar_admin)])
def verify_admin():
    return {"authenticated": True}


@router.post("/comparar", dependencies=[Depends(rate_limit_comparar)])
async def post_comparar_linha_pesquisa(body: CompararRequest):
    professores = await run_in_threadpool(listar_professores)
    resultado = await run_in_threadpool(compara_linha_pesquisa, body.linha_pesquisa, professores)
    return resultado


@router.get("/{professor_id}")
def get_professor(professor_id: UUID):
    try:
        return get_professor_by_id(str(professor_id))
    except ValueError:
        raise HTTPException(404, "Professor não encontrado")


# Rotas do admin

@router.post("", dependencies=[Depends(verificar_admin)])
async def post_professor(pdf: UploadFile):
    tmp_path = await _salvar_pdf_temp(pdf)
    try:
        professor_id, perfil = await run_in_threadpool(criar_professor, tmp_path)
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

    return {"id": professor_id, "professor": perfil}


@router.put("/{professor_id}", dependencies=[Depends(verificar_admin)])
async def put_professor(professor_id: UUID, pdf: UploadFile):
    tmp_path = await _salvar_pdf_temp(pdf)
    try:
        perfil = await run_in_threadpool(atualizar_professor, tmp_path, str(professor_id))
    except ValueError:
        raise HTTPException(404, "Professor não encontrado")
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

    return {"id": str(professor_id), "professor": perfil}


@router.delete("/{professor_id}", dependencies=[Depends(verificar_admin)])
def delete_professor(professor_id: UUID):
    try:
        deletar_professor(str(professor_id))
    except ValueError:
        raise HTTPException(404, "Professor não encontrado")

    return {"status": "removido", "id": str(professor_id)}