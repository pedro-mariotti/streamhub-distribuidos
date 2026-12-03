import os
import json

import psycopg2
import redis
from psycopg2 import pool
from fastapi import FastAPI, HTTPException
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI(title="catalogo")
Instrumentator().instrument(app).expose(app)

db_pool = pool.ThreadedConnectionPool(1, 10, os.environ["DATABASE_URL"])
cache = redis.Redis(
    host=os.environ.get("REDIS_HOST", "redis"),
    port=6379,
    socket_connect_timeout=1,   # se o Redis cair, falha rápido e cai no banco
    socket_timeout=1,
    decode_responses=True,
)
TTL = int(os.environ.get("CACHE_TTL", "30"))


def consultar_banco(sql, params=()):
    conn = db_pool.getconn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            cols = [c[0] for c in cur.description]
            return [dict(zip(cols, r)) for r in cur.fetchall()]
    finally:
        db_pool.putconn(conn)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/catalogo/musicas")
def listar():
    chave = "musicas:todas"
    try:
        valor = cache.get(chave)
        if valor:
            return {"origem": "cache", "dados": json.loads(valor)}
    except redis.RedisError as e:
        print(f"[catalogo] Redis indisponível: {e}", flush=True)

    dados = consultar_banco(
        "SELECT id, titulo, artista, duracao_seg FROM musicas ORDER BY id")
    try:
        cache.setex(chave, TTL, json.dumps(dados))
    except redis.RedisError:
        pass
    return {"origem": "banco", "dados": dados}


@app.get("/catalogo/musicas/{musica_id}")
def obter(musica_id: int):
    dados = consultar_banco(
        "SELECT id, titulo, artista, duracao_seg FROM musicas WHERE id = %s",
        (musica_id,))
    if not dados:
        raise HTTPException(status_code=404, detail="Música não encontrada")
    return dados[0]