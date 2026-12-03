"""Busca no TMDB uma imagem de cena (backdrop, sem texto) de cada filme da tira do cabeçalho
e grava os links em data/frames.json. Requer TMDB_API_KEY."""
import os, sys, json, requests
KEY = os.environ.get("TMDB_API_KEY") or sys.exit("Defina TMDB_API_KEY.")
FILMES = {"metropolis": 19, "tres-homens": 429, "poderoso-chefao": 238, "blade-runner": 78, "clube-da-luta": 550}  # ids do TMDB
out = {}
for slug, i in FILMES.items():
    for extra in ({"include_image_language": "null"}, {}):
        r = requests.get(f"https://api.themoviedb.org/3/movie/{i}/images", params={"api_key": KEY, **extra}, timeout=20)
        r.raise_for_status()
        b = r.json().get("backdrops", [])
        if b:
            out[slug] = "https://image.tmdb.org/t/p/w780" + b[0]["file_path"]; break
os.makedirs("data", exist_ok=True)
json.dump(out, open("data/frames.json", "w"), indent=1)
print(f"{len(out)} imagens")
