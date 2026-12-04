#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."
source .venv/bin/activate
mkdir -p resultados

esperar_sistema() {
  echo "Aguardando o sistema responder..."
  for i in $(seq 1 60); do
    if curl -fs -o /dev/null -H "Range: bytes=0-1" localhost:8080/stream/1; then
      sleep 10    # tempo extra para as demais réplicas ficarem prontas
      return 0
    fi
    sleep 2
  done
  echo "O sistema não respondeu a tempo."
  exit 1
}

for R in 1 3; do
  docker compose up -d --scale streaming=$R
  esperar_sistema
  for U in 100 500; do
    for REP in 1 2 3; do
      NOME="resultados/carga_u${U}_r${R}_rep${REP}"
      if [ -f "${NOME}.ok" ]; then
        echo ">>> ${NOME} já concluído, pulando"
        continue
      fi
      echo "=== $(date +%H:%M:%S) | ${U} usuários | ${R} réplica(s) | repetição ${REP} ==="
      locust -f loadtest/locustfile.py --headless -u $U -r 20 -t 2m \
        --host http://localhost:8080 --csv "$NOME" --only-summary \
        --exit-code-on-error 0
      python loadtest/resumo.py "${NOME}_stats.csv" | tee -a resultados/resumo.csv
      touch "${NOME}.ok"
      sleep 15
    done
  done
done

docker compose up -d --scale streaming=3
echo "Matriz concluída."