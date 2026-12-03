"""Detecta filmes novos no seu perfil do Filmow e completa os dados técnicos no TMDB
(ano, diretor, elenco, gênero, país, duração; notas são ignoradas). Resultado: data/novos.json.
Só entra no dashboard o que o TMDB confirma com ano compatível e diretor + gênero preenchidos."""
import os, re, json, sys, difflib, datetime, unicodedata, requests, pandas as pd
import xml.etree.ElementTree as ET
KEY = os.environ.get("TMDB_API_KEY") or sys.exit("Defina TMDB_API_KEY.")
LB = os.environ.get("LETTERBOXD_USER")  # ex.: Alexandre76ac
USER = os.environ.get("FILMOW_USER")  # ex.: seu-usuario (de filmow.com/usuario/seu-usuario/)
HOJE = datetime.date.today().isoformat()
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36", "Accept-Language": "pt-BR"}
GEN = {"Thriller": "Suspense"}
PAIS = {"US": "Estados Unidos", "GB": "Reino Unido", "FR": "França", "BR": "Brasil", "IT": "Itália", "DE": "Alemanha", "JP": "Japão", "KR": "Coreia do Sul",
        "ES": "Espanha", "CA": "Canadá", "MX": "México", "SE": "Suécia", "SU": "União Soviética", "AU": "Austrália", "IN": "Índia", "CN": "China", "AR": "Argentina"}
norm = lambda s: re.sub(r"[^a-z0-9 ]", "", unicodedata.normalize("NFD", str(s).lower()).encode("ascii", "ignore").decode()).strip()
load = lambda p, d: json.load(open(p, encoding="utf-8")) if os.path.exists(p) else d
save = lambda p, o: json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def tmdb(path, **p):
    r = requests.get("https://api.themoviedb.org/3" + path, params={"api_key": KEY, "language": "pt-BR", **p}, timeout=20)
    r.raise_for_status(); return r.json()

def registro(kind, id_, titulo, ano, dt):
    d = tmdb(f"/{kind}/{id_}", append_to_response="credits")
    dire = [c["name"] for c in d["credits"]["crew"] if c["job"] == "Director"][:3] if kind == "movie" else [c["name"] for c in d.get("created_by", [])][:3]
    g = d["genres"][0]["name"] if d["genres"] else None
    m = d.get("runtime") or (d.get("episode_run_time") or [None])[0]
    if not (dire and g): return None
    pa = d.get("production_countries") or [{"iso_3166_1": c, "name": c} for c in d.get("origin_country", [])]
    return dict(t=titulo or d.get("title"), a=ano, d=ano // 10 * 10, tp="Série" if kind == "tv" else "Curta" if m and m <= 40 else "Filme", ok=True, dt=dt,
                g=GEN.get(g, g), dir=dire, el=[c["name"] for c in d["credits"]["cast"][:4]], p=[PAIS.get(c["iso_3166_1"], c["name"]) for c in pa], m=m)

def _confirmar(titulo, ano, dt):
    if not ano: return None
    for kind in ("movie", "tv"):
        q = {"query": re.sub(r"\s*\(\d+ª Temporada\)", "", titulo), ("year" if kind == "movie" else "first_air_date_year"): ano}
        for r in tmdb(f"/search/{kind}", **q)["results"][:5]:
            y = int((r.get("release_date") or r.get("first_air_date") or "0")[:4] or 0)
            nomes = (r.get("title"), r.get("name"), r.get("original_title"), r.get("original_name"))
            if abs(y - ano) <= 1 and max(difflib.SequenceMatcher(None, norm(titulo), norm(n)).ratio() for n in nomes if n) >= .8:
                return registro(kind, r["id"], titulo, ano, dt)
    return None

def itens_letterboxd(xml):  # feed RSS público: título, ano, data assistida e id do TMDB (notas ignoradas)
    ns = {"l": "https://letterboxd.com", "t": "https://themoviedb.org"}
    for it in ET.fromstring(xml).iter("item"):
        v = lambda tag, p: (it.findtext(f"{p}:{tag}", namespaces=ns) or "").strip()
        if v("movieId", "t") and v("filmYear", "l"):
            yield it.findtext("guid"), v("filmTitle", "l"), int(v("filmYear", "l")), int(v("movieId", "t")), v("watchedDate", "l") or HOJE

BROWSER, _pw = os.environ.get("FILMOW_BROWSER"), {}
def baixar(url):  # com FILMOW_BROWSER=1 usa um Chrome real (perfil salvo em .filmow_perfil), que passa pela detecção de robô
    if BROWSER:
        if "pg" not in _pw:
            from playwright.sync_api import sync_playwright
            _pw["pw"] = sync_playwright().start()
            ctx = _pw["pw"].chromium.launch_persistent_context(".filmow_perfil", headless=False, locale="pt-BR")
            _pw["pg"] = ctx.pages[0] if ctx.pages else ctx.new_page()
        _pw["pg"].goto(url, wait_until="domcontentloaded"); _pw["pg"].wait_for_timeout(2500)
        return 200, _pw["pg"].content()
    r = requests.get(url, headers=H, timeout=30); return r.status_code, r.text

def confirmar(*a):  # um erro pontual do TMDB não derruba a execução inteira
    try: return _confirmar(*a)
    except requests.RequestException as e: print("AVISO TMDB:", e); return None

def filmow_vistos(user):
    pag, vistos = 1, {}
    while pag <= 80:
        code, texto = baixar(f"https://filmow.com/usuario/{user}/filmes/ja-vi/?pagina={pag}")
        if code != 200: raise RuntimeError(f"Filmow respondeu {code} (pode estar bloqueando o servidor)")
        achou = 0
        for tag, resto in re.findall(r'(<a[^>]*href="/[a-z0-9-]+-t\d+/"[^>]*>)(.{0,400})', texto, re.S):
            slug = re.search(r'href="(/[^"]+)"', tag).group(1)
            nome = re.search(r'title="([^"]+)"', tag) or re.search(r'alt="([^"]+)"', resto)
            if nome and slug not in vistos: vistos[slug] = nome.group(1).strip(); achou += 1
        if not achou: break
        pag += 1
    if not vistos: raise RuntimeError("Nenhum filme encontrado: o layout do Filmow mudou ou a página exige login.")
    return vistos

def ano_filmow(slug):
    t = baixar("https://filmow.com" + slug)[1]
    m = re.search(r'"(?:datePublished|dateCreated)"\s*:\s*"(\d{4})', t) or re.search(r'class="release"[^>]*>\s*\(?(\d{4})', t)
    return int(m.group(1)) if m else None

b = pd.read_excel("data/filmes.xlsx", sheet_name="Base Consolidada", header=3)
novos, aguardando = load("data/novos.json", []), []
chave = {(norm(n["t"]), n["a"]) for n in novos}
conhecidos = {norm(t) for t in b["Título"]} | {norm(n["t"]) for n in novos}
# 1) pendentes da planilha: entram se o TMDB confirmar
for _, r in b[(b["Status_Registro"] == "Pendente de revisão") & (b["Qtd_Visualizacoes"] > 0)].iterrows():
    if (norm(r["Título"]), int(r["Ano"])) in chave: continue
    rec = confirmar(r["Título"], int(r["Ano"]), str(r["Primeira_Visualizacao"])[:10])
    if rec: novos.append(rec); chave.add((norm(rec["t"]), rec["a"]))
# 2) filmes novos no perfil do Filmow
if USER:
    estado = set(load("data/filmow_vistos.json", []))
    try:
        vistos = filmow_vistos(USER)
    except Exception as e:
        print("AVISO Filmow:", e); vistos = {}
    for slug, nome in vistos.items():
        if slug in estado: continue
        if norm(nome) in conhecidos: estado.add(slug); continue
        rec = confirmar(nome, ano_filmow(slug), HOJE)
        if rec: novos.append(rec); conhecidos.add(norm(nome)); estado.add(slug); print("novo:", nome)
        else: aguardando.append(nome)
    save("data/filmow_vistos.json", sorted(estado))
# 3) filmes novos no Letterboxd (RSS)
if LB:
    estado = set(load("data/letterboxd_vistos.json", []))
    try:
        r = requests.get(f"https://letterboxd.com/{LB}/rss/", headers=H, timeout=30); r.raise_for_status()
        for guid, nome, ano, tid, dt in itens_letterboxd(r.content):
            if guid in estado: continue
            if norm(nome) in conhecidos: estado.add(guid); continue
            rec = registro("movie", tid, None, ano, dt)
            if rec and norm(rec["t"]) not in conhecidos:
                novos.append(rec); conhecidos.add(norm(rec["t"])); print("novo:", rec["t"])
            if rec: estado.add(guid)
            else: aguardando.append(nome)
    except Exception as e:
        print("AVISO Letterboxd:", e)
    save("data/letterboxd_vistos.json", sorted(estado))
save("data/novos.json", novos); save("data/aguardando.json", aguardando)
print(f"{len(novos)} adicionados automaticamente | {len(aguardando)} sem confirmação (não aparecem no dash)")
