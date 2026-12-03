# Cinemateca Pessoal
1. Suba esta pasta para um repositório no GitHub e ative **Settings > Pages > Deploy from branch (main, raiz)**.
2. Atualização automática a cada 6 horas (e a cada commit na planilha), sem ação sua.
3. Teste local: `python scripts/build_data.py && python -m http.server` e abra http://localhost:8000.

Regras dos dados: só entram títulos com `Qtd_Visualizacoes > 0` e status diferente de "Pendente de revisão". Pendentes aparecem no dashboard assim que a planilha for atualizada e o status mudar. Séries não entram nas horas.

## Atualização automática (Letterboxd + TMDB)
O GitHub Actions roda a cada 6 horas (e a cada commit na planilha). `scripts/sync.py`:
1. lê o feed RSS público do seu Letterboxd (`letterboxd.com/Alexandre76ac/rss/`): título, ano, **data real em que assistiu** e id do TMDB (notas são ignoradas);
2. busca no TMDB só diretor, elenco, gênero, país e duração;
3. adiciona em `data/novos.json` o filme que não estiver na base e tiver diretor e gênero confirmados; o que faltar fica em `data/aguardando.json` e não aparece no dashboard;
4. também completa pelo TMDB os títulos "Pendente de revisão" da planilha.
Configuração: secret `TMDB_API_KEY` (chave gratuita em themoviedb.org/settings/api). O usuário do Letterboxd já vem como padrão; para trocar, crie a variável `LETTERBOXD_USER`.
Se o Letterboxd bloquear o servidor do GitHub, o log mostra "AVISO Letterboxd" e nada é apagado; nesse caso rode `python scripts/atualizar_local.py` no seu computador (com `LETTERBOXD_USER` e `TMDB_API_KEY` definidos).
(O código de leitura do Filmow continua disponível como opção, mas não é mais usado.)
