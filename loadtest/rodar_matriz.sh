#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."
source .venv/bin/activate

for R in 1 3; do
  docker compose up -d --scale streaming=$R
  echo "Aguardando as $R réplica(s) ficarem saudáveis..."
  sleep 25
  for U in 100 500; do
    for REP in 1 2 3; do
      NOME="resultados/carga_u${U}_r${R}_rep${REP}"
      echo "=== ${U} usuários | ${R} réplica(s) | repetição ${REP} ==="
      locust -f loadtest/locustfile.py --headless -u $U -r 20 -t 2m \
        --host http://localhost:8080 --csv "$NOME" --only-summary
      python loadtest/resumo.py "${NOME}_stats.csv" | tee -a resultados/resumo.csv
      sleep 15
    done
  done
done
docker compose up -d --scale streaming=3