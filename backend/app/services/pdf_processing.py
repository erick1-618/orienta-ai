from liteparse import LiteParse
from pydantic import BaseModel, Field
from app.services.gemini import get_json_from_raw_text, sanitizar_texto
import json
import re


class ProfessorProfile(BaseModel):
    nome: str = Field(default="", max_length=200)
    resumo: str = Field(default="", max_length=2000)
    linhas_de_pesquisa: list[str] = Field(default_factory=list, max_length=30)
    areas_de_atuacao: list[str] = Field(default_factory=list, max_length=30)
    projetos_pesquisa: list[str] = Field(default_factory=list, max_length=30)
    publicacoes_recentes: list[str] = Field(default_factory=list, max_length=20)
    palavras_chave: list[str] = Field(default_factory=list, max_length=15)


def extract_text(pdf_path):
    parser = LiteParse()
    result = parser.parse(pdf_path)
    return result.text


def _clean_str_list(items, max_items: int, max_len: int = 300) -> list[str]:
    if not isinstance(items, list):
        return []
    result = []
    for item in items:
        if isinstance(item, str):
            cleaned = sanitizar_texto(item)[:max_len]
            if cleaned:
                result.append(cleaned)
        if len(result) >= max_items:
            break
    return result


def parse_llm_json(raw: str) -> dict:
    """Remove markdown fences e valida estritamente o perfil extraído contra o schema esperado."""
    cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    data = json.loads(cleaned)
    if not isinstance(data, dict):
        raise ValueError("Resposta do LLM não é um objeto JSON válido")

    validated = ProfessorProfile(
        nome=sanitizar_texto(str(data.get("nome", "")))[:200],
        resumo=sanitizar_texto(str(data.get("resumo", "")))[:2000],
        linhas_de_pesquisa=_clean_str_list(data.get("linhas_de_pesquisa"), 30),
        areas_de_atuacao=_clean_str_list(data.get("areas_de_atuacao"), 30),
        projetos_pesquisa=_clean_str_list(data.get("projetos_pesquisa"), 30),
        publicacoes_recentes=_clean_str_list(data.get("publicacoes_recentes"), 20),
        palavras_chave=_clean_str_list(data.get("palavras_chave"), 15, max_len=100),
    )
    return validated.model_dump()

def filtrar_secoes_relevantes(texto: str) -> str:
    """
    Otimiza textos brutos de PDFs Lattes (incluindo CVs com +100 páginas):
    1. Trunca seções massivas irrelevantes (Bancas, Orientações, Eventos, Cursos, etc.)
    2. Limita o volume da seção de Produção Bibliográfica para os artigos mais recentes
    3. Aplica trava de segurança em no máximo 12.000 caracteres (~3.000 tokens)
    """
    # 1. Cortar seções de grande volume que não impactam a extração do perfil técnico
    padrao_corte = r'\n\s*(Bancas|Orientações|Eventos|Participação em eventos|Organização de eventos|Demais tipos de produção técnica|Prêmios e títulos)\b'
    match = re.search(padrao_corte, texto, re.IGNORECASE)
    if match:
        texto = texto[:match.start()]

    # 2. Se a Produção Bibliográfica for extensa, limitar o trecho (os mais recentes ficam no início)
    prod_match = re.search(r'\n\s*Produção bibliográfica\b', texto, re.IGNORECASE)
    if prod_match:
        inicio_prod = prod_match.start()
        texto = texto[:inicio_prod + 5000]

    # 3. Trava de segurança no comprimento total (~3.000 tokens)
    return texto[:12000].strip()

def get_json(pdf_path):
    text = extract_text(pdf_path)
    text = filtrar_secoes_relevantes(text)
    str_json = get_json_from_raw_text(text)
    return parse_llm_json(str_json)