import os
import time
import hashlib
import secrets

import jwt
import psycopg2
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI(title="auth")
Instrumentator().instrument(app).expose(app)   # cria o endpoint /metrics

DATABASE_URL = os.environ["DATABASE_URL"]
JWT_SECRET = os.environ.get("JWT_SECRET", "segredo-de-desenvolvimento")


class Credenciais(BaseModel):
    email: str
    senha: str


def hash_senha(senha: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(8)
    h = hashlib.pbkdf2_hmac("sha256", senha.encode(), salt.encode(), 100_000).hex()
    return f"{salt}${h}"


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/auth/register", status_code=201)
def register(d: Credenciais):
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO usuarios (email, senha_hash) VALUES (%s, %s) RETURNING id",
                (d.email, hash_senha(d.senha)),
            )
            uid = cur.fetchone()[0]
    except psycopg2.errors.UniqueViolation:
        raise HTTPException(status_code=409, detail="E-mail já cadastrado")
    finally:
        conn.close()
    return {"id": uid, "email": d.email}


@app.post("/auth/login")
def login(d: Credenciais):
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, senha_hash FROM usuarios WHERE email = %s", (d.email,))
            row = cur.fetchone()
    finally:
        conn.close()
    if not row:
        raise HTTPException(status_code=401, detail="Credenciais inválidas")
    uid, armazenado = row
    salt = armazenado.split("$")[0]
    if hash_senha(d.senha, salt) != armazenado:
        raise HTTPException(status_code=401, detail="Credenciais inválidas")
    token = jwt.encode({"sub": str(uid), "exp": int(time.time()) + 3600},
                       JWT_SECRET, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer"}