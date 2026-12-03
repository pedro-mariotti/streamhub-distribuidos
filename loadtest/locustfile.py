import random
from locust import HttpUser, task, between


class Ouvinte(HttpUser):
    wait_time = between(0.5, 1.5)        # pausa entre ações, como um usuário real

    @task(3)
    def listar_catalogo(self):
        self.client.get("/catalogo/musicas", name="/catalogo/musicas")

    @task(5)
    def tocar(self):
        mid = random.randint(1, 30)
        self.client.get(f"/stream/{mid}", headers={"Range": "bytes=0-65535"},
                        name="/stream/[id]")