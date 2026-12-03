import os
import json
import time

import pika
import psycopg2

DATABASE_URL = os.environ["DATABASE_URL"]
RABBIT_HOST = os.environ.get("RABBIT_HOST", "rabbitmq")
RABBIT_USER = os.environ.get("RABBIT_USER", "streamhub")
RABBIT_PASS = os.environ.get("RABBIT_PASS", "streamhub")


def conectar_db():
    while True:
        try:
            c = psycopg2.connect(DATABASE_URL)
            c.autocommit = True
            return c
        except Exception as e:
            print(f"[worker] aguardando banco: {e}", flush=True)
            time.sleep(2)


def main():
    db = conectar_db()
    while True:                                   # reconecta se o RabbitMQ cair
        try:
            params = pika.ConnectionParameters(
                host=RABBIT_HOST,
                credentials=pika.PlainCredentials(RABBIT_USER, RABBIT_PASS),
                heartbeat=60,
            )
            conn = pika.BlockingConnection(params)
            ch = conn.channel()
            ch.queue_declare(queue="reproducoes", durable=True)
            ch.basic_qos(prefetch_count=10)

            def callback(ch, method, props, body):
                nonlocal db
                try:
                    ev = json.loads(body)
                    with db.cursor() as cur:
                        cur.execute(
                            "INSERT INTO historico_reproducao (musica_id, usuario_id) "
                            "VALUES (%s, %s)", (ev["musica_id"], ev.get("usuario_id")))
                    ch.basic_ack(delivery_tag=method.delivery_tag)   # ack só após gravar
                except Exception as e:
                    print(f"[worker] erro ao gravar, devolvendo à fila: {e}", flush=True)
                    ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
                    time.sleep(1)
                    db = conectar_db()

            ch.basic_consume(queue="reproducoes", on_message_callback=callback)
            print("[worker] consumindo a fila 'reproducoes'", flush=True)
            ch.start_consuming()
        except Exception as e:
            print(f"[worker] conexão com RabbitMQ perdida: {e}", flush=True)
            time.sleep(3)


if __name__ == "__main__":
    main()