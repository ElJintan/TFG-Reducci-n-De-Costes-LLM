import json

RUTA = "D:/TFG/raw/corpus_final.jsonl"
n_corrupto = 0
total = 0
ejemplo = None

for l in open(RUTA, encoding="utf-8"):
    t = json.loads(l)["texto"]
    total += 1
    if "�" in t:        # caracter de reemplazo = corrupcion REAL
        n_corrupto += 1
        if ejemplo is None:
            ejemplo = t

print(f"Registros con corrupcion REAL (U+FFFD): {n_corrupto:,} de {total:,}")
if ejemplo:
    print("Ejemplo corrupto:", repr(ejemplo[:80]))

# Mostrar como esta REALMENTE guardado el primer registro (repr no miente)
for l in open(RUTA, encoding="utf-8"):
    print("\nPrimer registro tal cual esta en disco:")
    print(repr(json.loads(l)["texto"][:80]))
    break
