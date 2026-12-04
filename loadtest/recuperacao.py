import csv
import sys

primeiro = ultimo = None
with open(sys.argv[1]) as f:
    for row in csv.DictReader(f):
        if row["Name"] != "Aggregated":
            continue
        if float(row["Failures/s"] or 0) > 0:
            t = int(row["Timestamp"])
            primeiro = primeiro or t
            ultimo = t
if primeiro:
    print(f"Houve erros por {ultimo - primeiro + 1} s")
else:
    print("Nenhum erro registrado durante o teste")