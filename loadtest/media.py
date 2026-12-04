import csv
import re
from collections import defaultdict

dados = defaultdict(list)
with open("resultados/resumo.csv") as f:
    for linha in csv.reader(f):
        m = re.search(r"carga_u(\d+)_r(\d+)_rep(\d+)", linha[0])
        if not m:
            continue
        u, r, _ = map(int, m.groups())
        dados[(u, r)].append((float(linha[1]), float(linha[2]), float(linha[3])))

print("usuarios,replicas,repeticoes,req_s,p95_ms,erros_pct")
for (u, r), v in sorted(dados.items()):
    n = len(v)
    print(f"{u},{r},{n},{sum(x[0] for x in v)/n:.1f},"
          f"{sum(x[1] for x in v)/n:.0f},{sum(x[2] for x in v)/n:.2f}")