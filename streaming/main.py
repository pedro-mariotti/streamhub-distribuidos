import os
import json
import socket

import pika
from fastapi import FastAPI, Request, Response, HTTPException, BackgroundTasks
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI(title="streaming")
Instrumentator().instrument(app).expose(app)

AUDIO_DIR = os.environ.get("AUDIO_DIR", "/audio")
CHUNK = 64 * 1024                       # 64 KB por bloco
INSTANCIA = socket.gethostname()        # id do contêiner: mostra qual réplica respondeu

RABBIT_HOST = os.environ.get("RABBIT_HOST", "rabbitmq")
RABBIT_USER = os.environ.get("RABBIT_USER", "streamhub")
RABBIT_PASS = os.environ.get("RABBIT_PASS", "streamhub")


def publicar_evento(musica_id: int):
    """Publica o evento de reprodução na fila. Roda em segundo plano:
    se o RabbitMQ falhar, o áudio continua sendo entregue."""
    try:
        params = pika.ConnectionParameters(
            host=RABBIT_HOST,
            credentials=pika.PlainCredentials(RABBIT_USER, RABBIT_PASS),
            connection_attempts=1, socket_timeout=2,
        )
        conn = pika.BlockingConnection(params)
        ch = conn.channel()
        ch.queue_declare(queue="reproducoes", durable=True)
        ch.basic_publish(
            exchange="", routing_key="reproducoes",
            body=json.dumps({"musica_id": musica_id}),
            properties=pika.BasicProperties(delivery_mode=2),  # mensagem persistente
        )
        conn.close()
    except Exception as e:
        print(f"[streaming] falha ao publicar evento: {e}", flush=True)


@app.get("/health")
def health():
    return {"status": "ok", "instancia": INSTANCIA}


@app.get("/stream/{musica_id}")
def stream(musica_id: int, request: Request, tarefas: BackgroundTasks):
    caminho = os.path.join(AUDIO_DIR, f"{musica_id}.mp3")
    if not os.path.isfile(caminho):
        raise HTTPException(status_code=404, detail="Arquivo de áudio não encontrado")

    tamanho = os.path.getsize(caminho)
    inicio, fim = 0, min(CHUNK - 1, tamanho - 1)

    rng = request.headers.get("range")           # ex.: "bytes=0-65535"
    if rng and rng.startswith("bytes="):
        ini, _, f = rng[6:].partition("-")
        inicio = int(ini) if ini else 0
        fim = int(f) if f else inicio + CHUNK - 1
        fim = min(fim, tamanho - 1)
    if inicio >= tamanho:
        raise HTTPException(status_code=416, detail="Faixa fora do arquivo")

    with open(caminho, "rb") as arq:
        arq.seek(inicio)
        dados = arq.read(fim - inicio + 1)

    if inicio == 0:                               # só o primeiro bloco conta como "reprodução"
        tarefas.add_task(publicar_evento, musica_id)

    return Response(
        content=dados, status_code=206, media_type="audio/mpeg",
        headers={
            "Content-Range": f"bytes {inicio}-{fim}/{tamanho}",
            "Accept-Ranges": "bytes",
            "X-Instancia": INSTANCIA,
        },
    )