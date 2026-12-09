#!/usr/bin/env python3
"""Verifica links de eventos e fontes e confere as datas dos eventos na própria página.

Pensado para rodar no GitHub Actions (rede aberta). Só biblioteca padrão.

Uso:
  python3 scripts/verificar.py [--aplicar] [--so-eventos] [--limite N] [--autoteste]

  (sem --aplicar)  só imprime e grava o relatório em registros_local/ (fora do Git)
  --aplicar        grava status_url/link_status e ultima_checagem em fontes.json/eventos.json
  --autoteste      testa a detecção de datas com textos de exemplo (não usa rede)

Para cada evento: abre `link`, guarda o código HTTP, o endereço final e procura no texto da
página o dia de início e de fim (por extenso, em português ou inglês, ou dd/mm, ou AAAA-MM-DD),
o ano e a cidade. Resultados por evento:
  data_ok          início e fim encontrados na página
  data_parcial     só uma das datas encontrada
  data_nao_achada  página lida (tem texto), mas sem a data do evento
  sem_texto        página com pouco texto (provável conteúdo montado por JavaScript): conferir à mão
  link_quebrado    erro de rede ou HTTP 4xx/5xx (exceto bloqueio)
  bloqueio_robo    403/429/999: o site recusa robôs; conferir à mão
Para cada fonte só se checa se a URL responde.
Nunca altera datas, títulos ou selos; só `status_url`/`link_status` e `ultima_checagem`.
"""
import argparse, concurrent.futures as cf, datetime as dt, html, json, re, sys, unicodedata, urllib.request, urllib.error
from pathlib import Path
from urllib.parse import urlsplit

RAIZ = Path(__file__).resolve().parent.parent
UA = "Mozilla/5.0 (compatible; eventos-industriais-verificador/1.0; +https://github.com/projetoindustrial/eventos-industriais)"
MESES = ["janeiro", "fevereiro", "marco", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
MESES_EN = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def texto_visivel(h):
    h = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", h)
    h = re.sub(r"(?is)<!--.*?-->", " ", h)
    h = re.sub(r"(?s)<[^>]+>", " ", h)
    return re.sub(r"\s+", " ", html.unescape(h))


def _nome_mes(m):
    pt, en = MESES[m - 1], MESES_EN[m - 1]
    return list(dict.fromkeys([pt, pt[:3], en, en[:3]] + (["sept"] if m == 9 else [])))


def acha_dia(t, d, m, a):
    """True se o texto (já sem acento e minúsculo) cita o dia d do mês m."""
    t = " " + t + " "
    if re.search(rf"\b{a}-{m:02d}-{d:02d}\b|\b0?{d}/0?{m}(?:/{a}|/{a % 100:02d})?\b", t):
        return True
    for nm in _nome_mes(m):
        # "24 de agosto", "24 agosto", "agosto 24", "24 of august"
        if re.search(rf"\b0?{d}(?:o|º)?\s*(?:de|of)?\s*{nm}\b|\b{nm}\.?\s*0?{d}\b", t):
            return True
        # intervalos: "24 a 26 de agosto", "24-26 de agosto", "24, 25 e 26 de agosto", "24 to 26 august"
        if re.search(rf"\b0?{d}\b\s*(?:[,;]\s*\d{{1,2}}\s*)*(?:a|e|ate|to|and|-|–|—)\s*\d{{1,2}}\s*(?:de|of)?\s*{nm}\b", t):
            return True
        if re.search(rf"\b\d{{1,2}}\s*(?:a|e|ate|to|and|-|–|—)\s*0?{d}\b\s*(?:de|of)?\s*{nm}\b", t):
            return True
        if re.search(rf"\b0?{d}\b\s*(?:de)?\s*{nm}\s*(?:a|ate|to|-|–)\s*\d{{1,2}}", t):
            return True
    return False


def acha_intervalo(t, d1, d2, m):
    """Dois dias do mesmo mês próximos entre si e perto do nome do mês, em qualquer ordem textual."""
    for nm in _nome_mes(m):
        if re.search(rf"\b0?{d1}\b.{{0,40}}?\b0?{d2}\b[^\d]{{0,14}}\b{nm}\b", t): return True
        if re.search(rf"\b{nm}\b[^\d]{{0,14}}\b0?{d1}\b.{{0,40}}?\b0?{d2}\b", t): return True
    return False


def confere_datas(texto, inicio, fim):
    """Devolve (situacao, detalhe) comparando o texto da página com início/fim do evento."""
    t = sem_acento(texto)
    di = dt.datetime.fromisoformat(inicio[:19]); df = dt.datetime.fromisoformat((fim or inicio)[:19])
    ok_i = acha_dia(t, di.day, di.month, di.year)
    ok_f = acha_dia(t, df.day, df.month, df.year)
    if not (ok_i and ok_f) and di.month == df.month and di.day != df.day and acha_intervalo(t, di.day, df.day, di.month):
        ok_i = ok_f = True
    mesmo = (di.date() == df.date())
    ano = str(di.year) in t
    if (ok_i and ok_f) or (mesmo and ok_i):
        return "data_ok", f"início {di:%d/%m} {'e fim ' + format(df, '%d/%m') if not mesmo else ''}".strip() + (" e ano" if ano else "")
    if ok_i or ok_f:
        return "data_parcial", f"achou {'início' if ok_i else 'fim'} ({di:%d/%m}–{df:%d/%m})"
    return "data_nao_achada", f"não achou {di:%d/%m}–{df:%d/%m}" + (" (ano consta)" if ano else "")


def baixa(url, limite=1_500_000):
    import time
    r = _baixa1(url, limite)
    if (isinstance(r[0], str) and r[0].startswith("erro:")) or (isinstance(r[0], int) and r[0] >= 500):
        time.sleep(3); r2 = _baixa1(url, limite)
        if not (isinstance(r2[0], str) or r2[0] >= 500): return r2
        return r2 if isinstance(r2[0], int) else r
    return r


def _baixa1(url, limite=1_500_000):
    rq = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,*/*;q=0.8", "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.5"})
    try:
        with urllib.request.urlopen(rq, timeout=25) as r:
            corpo = r.read(limite)
            cs = r.headers.get_content_charset() or "utf-8"
            return r.status, r.geturl(), corpo.decode(cs, errors="replace"), r.headers.get_content_type()
    except urllib.error.HTTPError as e:
        return e.code, url, "", ""
    except urllib.error.URLError as e:  # DNS (gaierror), TLS (SSLError), timeout, recusa de conexão
        return f"erro:URLError:{type(e.reason).__name__}", url, "", ""
    except Exception as e:
        return f"erro:{type(e).__name__}", url, "", ""


def classe_status(cod):
    if isinstance(cod, str) and any(k in cod for k in ("RemoteDisconnected", "ConnectionReset")):
        return "bloqueio_robo"  # o servidor derrubou a conexão: típico de bloqueio a robôs
    if isinstance(cod, int):
        if cod < 400: return "ok"
        if cod in (401, 403, 405, 429, 999, 503): return "bloqueio_robo"
        return "quebrada"
    return "quebrada"


def checa_evento(e):
    cod, final, corpo, tipo = baixa(e["link"])
    st = classe_status(cod)
    r = {"id": e["id"], "titulo": e["titulo"], "link": e["link"], "http": cod, "final": final, "link_status": st, "detalhe_http": str(cod)}
    if st != "ok":
        r["resultado"] = "bloqueio_robo" if st == "bloqueio_robo" else "link_quebrado"; r["detalhe"] = str(cod); return r
    if "pdf" in tipo:
        r["resultado"] = "sem_texto"; r["detalhe"] = "PDF"; return r
    tx = texto_visivel(corpo)
    r["tamanho_texto"] = len(tx)
    if len(tx) < 800:
        r["resultado"] = "sem_texto"; r["detalhe"] = "pouco texto (JavaScript?)"; return r
    sit, det = confere_datas(tx, e["inicio"], e.get("fim"))
    cidade = (e.get("cidade") or "").split("/")[0]
    r["resultado"], r["detalhe"] = sit, det
    r["cidade_na_pagina"] = bool(cidade) and sem_acento(cidade) in sem_acento(tx)
    return r


def checa_fonte(f):
    cod, final, _, _ = baixa(f["url"], limite=20_000)
    return {"id": f["id"], "instituicao": f["instituicao"], "url": f["url"], "http": cod, "final": final, "status_url": classe_status(cod), "detalhe": str(cod)}


def autoteste():
    casos = [
        ("Plástico Brasil 15 a 19 de março de 2027 São Paulo Expo", "2027-03-15T11:00:00", "2027-03-19T19:00:00", "data_ok"),
        ("de 8 a 10 de junho de 2027 FCE Pharma", "2027-06-08T11:00:00", "2027-06-10T19:00:00", "data_ok"),
        ("22, 23, 24 e 25 de junho 2027", "2027-06-22T13:00:00", "2027-06-25T18:00:00", "data_ok"),
        ("Dates: 24-26 August 2027, Expo Center Norte", "2027-08-24T00:00:00", "2027-08-26T23:59:00", "data_ok"),
        ("de 24/08/2027 a 26/08/2027", "2027-08-24T00:00:00", "2027-08-26T23:59:00", "data_ok"),
        ("13 a 15 de abril de 2027 Distrito Anhembi", "2027-04-13T13:00:00", "2027-04-15T21:00:00", "data_ok"),
        ("04 a 08 de maio de 2027", "2027-05-04T10:00:00", "2027-05-08T17:00:00", "data_ok"),
        ("21 de setembro de 2027 abertura", "2027-09-21T00:00:00", "2027-09-24T23:59:00", "data_parcial"),
        ("MAY 18 | 19 | 20 | 21, 2027 Fortaleza", "2027-05-18T00:00:00", "2027-05-21T23:59:00", "data_ok"),
        ("19 | 20 | 21 outubro 2027", "2027-10-19T10:00:00", "2027-10-21T20:00:00", "data_ok"),
        ("20 - 24 Sept 2027 Belém", "2027-09-20T00:00:00", "2027-09-24T23:59:00", "data_ok"),
        ("Sem data divulgada ainda 2027", "2027-09-21T00:00:00", "2027-09-24T23:59:00", "data_nao_achada"),
        ("evento em 5 de outubro", "2027-10-26T00:00:00", "2027-10-28T23:59:00", "data_nao_achada"),
        ("2027-10-19 a 2027-10-21 São Paulo", "2027-10-19T10:00:00", "2027-10-21T20:00:00", "data_ok"),
    ]
    falhas = 0
    for texto, i, f, esperado in casos:
        r, d = confere_datas(texto, i, f)
        if r != esperado:
            falhas += 1; print(f"FALHOU: {texto!r} -> {r} ({d}), esperado {esperado}")
    print(f"autoteste: {len(casos) - falhas}/{len(casos)} ok")
    return 1 if falhas else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aplicar", action="store_true"); ap.add_argument("--so-eventos", action="store_true")
    ap.add_argument("--limite", type=int, default=0); ap.add_argument("--autoteste", action="store_true")
    a = ap.parse_args()
    if a.autoteste: sys.exit(autoteste())
    hoje = dt.date.today().isoformat()
    eventos = json.loads((RAIZ / "eventos.json").read_text(encoding="utf-8"))
    fontes = json.loads((RAIZ / "fontes.json").read_text(encoding="utf-8"))
    ev_l = [e for e in eventos if e.get("link")][: a.limite or None]
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        res_e = list(ex.map(checa_evento, ev_l))
        res_f = [] if a.so_eventos else list(ex.map(checa_fonte, [f for f in fontes if f.get("url")][: a.limite or None]))
    cont = {}
    for r in res_e: cont[r["resultado"]] = cont.get(r["resultado"], 0) + 1
    st = {}
    for r in res_f: st[r["status_url"]] = st.get(r["status_url"], 0) + 1
    L = [f"# Verificação de links — {hoje}", "", f"Eventos: {len(res_e)} | " + ", ".join(f"{k}={v}" for k, v in sorted(cont.items())),
         f"Fontes: {len(res_f)} | " + (", ".join(f"{k}={v}" for k, v in sorted(st.items())) or "não verificadas"), "",
         "## Eventos", "", "| Evento | HTTP | Resultado | Detalhe | Cidade na página |", "|---|---|---|---|---|"]
    for r in sorted(res_e, key=lambda x: x["resultado"]):
        L.append(f"| {r['titulo'][:60].replace('|','/')} | {r['http']} | {r['resultado']} | {str(r.get('detalhe','')).replace('|','/')} | {'sim' if r.get('cidade_na_pagina') else ('não' if 'cidade_na_pagina' in r else '-')} |")
    ruins = [r for r in res_f if r["status_url"] != "ok"]
    L += ["", f"## Fontes com problema ({len(ruins)})", "", "| Fonte | HTTP | Situação | URL |", "|---|---|---|---|"]
    L += [f"| {r['instituicao'][:50].replace('|','/')} | {r['http']} | {r['status_url']} | {r['url']} |" for r in ruins]
    rel = RAIZ / "registros_local" / f"verificacao_{hoje}"
    (RAIZ / "registros_local").mkdir(exist_ok=True)
    rel.with_suffix(".md").write_text("\n".join(L) + "\n", encoding="utf-8")
    rel.with_suffix(".json").write_text(json.dumps({"data": hoje, "eventos": res_e, "fontes": res_f}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("\n".join(L[:6])); print(f"Relatório: registros_local/verificacao_{hoje}.md")
    if a.aplicar:
        pe = {r["id"]: r for r in res_e}; pf = {r["id"]: r for r in res_f}
        for e in eventos:
            if e["id"] in pe: e["link_status"] = pe[e["id"]]["link_status"]; e["data_status"] = pe[e["id"]]["resultado"]; e["status_detalhe"] = pe[e["id"]]["detalhe_http"]; e["ultima_checagem"] = hoje
        for f in fontes:
            if f["id"] in pf:
                f["status_url"] = pf[f["id"]]["status_url"]
                f["status_detalhe"] = pf[f["id"]]["detalhe"]
                f["ultima_checagem"] = hoje
                f["falhas_seguidas"] = (f.get("falhas_seguidas", 0) + 1) if f["status_url"] == "quebrada" else 0
        (RAIZ / "eventos.json").write_text(json.dumps(eventos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        (RAIZ / "fontes.json").write_text(json.dumps(fontes, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print("Gravado status em eventos.json e fontes.json.")


if __name__ == "__main__":
    main()
