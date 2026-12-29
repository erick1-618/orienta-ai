import os
import secrets
from dotenv import load_dotenv
from fastapi import Header, HTTPException, Request

from app.security import admin_brute_force, get_client_ip

load_dotenv(".env")


def verificar_admin(request: Request, authorization: str = Header(None)):
    client_ip = get_client_ip(request)
    admin_brute_force.check_blocked(client_ip)

    admin_token = os.environ.get("ADMIN_TOKEN", "")
    if not admin_token:
        raise HTTPException(503, "Autenticação administrativa não configurada")

    if authorization is None or not authorization.startswith("Bearer "):
        admin_brute_force.record_failure(client_ip)
        raise HTTPException(401, "Não autorizado")

    token = authorization.removeprefix("Bearer ").strip()

    if not token or not secrets.compare_digest(token, admin_token):
        admin_brute_force.record_failure(client_ip)
        raise HTTPException(401, "Credenciais inválidas")

    admin_brute_force.record_success(client_ip)