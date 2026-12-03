import csv
import sys

arquivo = sys.argv[1]
with open(arquivo) as f:
    for row in csv.DictReader(f):
        if row["Name"] == "Aggregated":
            total = int(row["Request Count"])
            falhas = int(row["Failure Count"])
            print(f"{arquivo},{float(row['Requests/s']):.1f},{row['95%']},{100*falhas/total:.2f}")