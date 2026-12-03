"""Lê data/filmes.xlsx (aba 'Base Consolidada') e gera data.json só com filmes ASSISTIDOS e CONFIRMADOS."""
import json, sys, pandas as pd
SRC = sys.argv[1] if len(sys.argv) > 1 else "data/filmes.xlsx"
b = pd.read_excel(SRC, sheet_name="Base Consolidada", header=3)
b = b[(b["Qtd_Visualizacoes"] > 0) & (b["Status_Registro"] != "Pendente de revisão")]  # só assistidos e confirmados
b = b.drop_duplicates(["Título", "Ano"])
def tipo(t):
    return "Série" if ("Série" in t or "Minissérie" in t) else "Curta" if ("Curta" in t or "Especial" in t) else "Filme"
lst = lambda s: [x.strip() for x in str(s).split(";") if x.strip()]
out = []
for _, r in b.iterrows():
    ok = True  # pendentes já foram filtrados acima; entram quando a planilha for atualizada
    out.append(dict(t=r["Título"], a=int(r["Ano"]), d=int(r["Década"]), tp=tipo(r["Tipo"]), ok=ok,
        dt=str(r["Primeira_Visualizacao"])[:10], g=r["Gênero principal"] if ok else None,
        dir=lst(r["Diretor"]) if ok else [], el=lst(r["Elenco"])[:4] if ok else [],
        p=lst(r["País"]) if ok else [], m=int(r["Duração"]) if ok else None))
import os
if os.path.exists("data/novos.json"):  # confirmados automaticamente (Filmow + TMDB)
    vistos = {(o["t"], o["a"]) for o in out}
    out += [n for n in json.load(open("data/novos.json", encoding="utf-8")) if (n["t"], n["a"]) not in vistos]
json.dump(out, open("data.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(f"{len(out)} títulos no dashboard")
