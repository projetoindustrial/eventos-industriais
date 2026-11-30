#!/usr/bin/env python3
"""Rotina de atualização do repositório eventos-industriais.

Uso (na raiz do repositório):
  python3 scripts/rotina.py validar
  python3 scripts/rotina.py ingerir-fontes   staging/candidatos.json [--aplicar] [--aceitar-vertical-nova]
  python3 scripts/rotina.py ingerir-eventos  staging/eventos_novos.json [--aplicar]
  python3 scripts/rotina.py sincronizar
  python3 scripts/rotina.py checar-links [--so-novas]

Sem --aplicar, tudo roda em modo simulação (nada é gravado).
Só biblioteca padrão do Python 3.8+.
"""
import argparse, csv, datetime as dt, json, re, sys, urllib.request, urllib.error
from pathlib import Path
from urllib.parse import urlsplit

RAIZ = Path(__file__).resolve().parent.parent
FONTES, EVENTOS = RAIZ / "fontes.json", RAIZ / "eventos.json"
SELOS = {"gratuito", "inscricao", "seletivo", "restrito", "pago", "verificar"}
MODOS_FONTE = {"online", "presencial", "hibrido"}
MODOS_EVENTO = {"online", "presencial", "hibrido"}
CERTIFICADOS = {"Sim", "Não", "Parcial", "A confirmar", "Declaração"}
CAMPOS_FONTE = ["id", "instituicao", "tema", "vertical", "formato", "modo", "selo",
                "certificado", "url", "destaque"]
OBRIG_FONTE = ["instituicao", "tema", "vertical", "formato", "modo", "selo", "url"]
OBRIG_EVENTO = ["fonte_id", "titulo", "inicio", "modo", "link", "selo", "verificado_em"]
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?([+-]\d{2}:\d{2}|Z)$")
DATA = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def carregar(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def gravar(p, dados):
    """Mantém o formato original de cada arquivo: fontes.json compacto, eventos.json indentado."""
    if Path(p).name == "fontes.json":
        txt = json.dumps(dados, ensure_ascii=False, separators=(",", ":"))
    else:
        txt = json.dumps(dados, ensure_ascii=False, indent=1) + "\n"
    Path(p).write_text(txt, encoding="utf-8")


def ler_entrada(caminho):
    p = Path(caminho)
    if p.suffix.lower() == ".csv":
        with p.open(encoding="utf-8-sig", newline="") as fh:
            return [{k.strip(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(fh)]
    d = carregar(p)
    if not isinstance(d, list):
        sys.exit("ERRO: o arquivo de entrada deve ser uma lista JSON (ou CSV com cabeçalho).")
    return d


def chave_url(u):
    if not u:
        return None
    s = urlsplit(u.strip())
    host = s.netloc.lower().removeprefix("www.")
    return host + s.path.rstrip("/").lower()


def chave_nome(n):
    return re.sub(r"[^a-z0-9]+", " ", (n or "").lower()).strip()


def url_ok(u):
    s = urlsplit(u or "")
    return s.scheme in ("http", "https") and bool(s.netloc)


def bool_campo(v):
    if isinstance(v, bool):
        return v
    return str(v).strip().lower() in ("1", "true", "sim", "s", "yes", "x")


# ---------------------------------------------------------------- validar
def problemas_base():
    erros, avisos = [], []
    fontes, eventos = carregar(FONTES), carregar(EVENTOS)
    ids = [x.get("id") for x in fontes]
    for i, c in {i: ids.count(i) for i in ids}.items():
        if c > 1:
            erros.append(f"fontes.json: id duplicado {i}")
    for x in fontes:
        for c in OBRIG_FONTE:
            if not x.get(c) and c != "url":
                erros.append(f"fontes.json {x.get('id')}: campo obrigatório vazio '{c}'")
        if x.get("selo") not in SELOS:
            erros.append(f"fontes.json {x.get('id')}: selo inválido '{x.get('selo')}'")
        if x.get("modo") not in MODOS_FONTE:
            erros.append(f"fontes.json {x.get('id')}: modo inválido '{x.get('modo')}'")
        if x.get("url") and not url_ok(x["url"]):
            erros.append(f"fontes.json {x.get('id')}: url inválida")
        if not x.get("url"):
            avisos.append(f"fontes.json {x.get('id')} ({x.get('instituicao')}): sem URL")
    vistos = {}
    for x in fontes:
        k = chave_url(x.get("url"))
        if k:
            vistos.setdefault(k, []).append(x["id"])
    for k, l in vistos.items():
        if len(l) > 1:
            avisos.append(f"fontes.json: URL repetida {k} em {', '.join(l)}")
    eids = [e.get("id") for e in eventos]
    for i, c in {i: eids.count(i) for i in eids}.items():
        if c > 1:
            erros.append(f"eventos.json: id duplicado {i}")
    for e in eventos:
        erros += erros_evento(e, set(ids), prefixo=f"eventos.json {e.get('id')}", exigir_cidade=False)
        if e.get("modo") in ("presencial", "hibrido") and not e.get("cidade"):
            avisos.append(f"eventos.json {e.get('id')}: presencial sem 'cidade'")
    return erros, avisos


def erros_evento(e, ids_fontes, prefixo="evento", exigir_cidade=True):
    er = []
    for c in OBRIG_EVENTO:
        if not e.get(c):
            er.append(f"{prefixo}: campo obrigatório vazio '{c}'")
    if e.get("fonte_id") and e["fonte_id"] not in ids_fontes:
        er.append(f"{prefixo}: fonte_id '{e['fonte_id']}' não existe em fontes.json")
    for c in ("inicio", "fim"):
        if e.get(c) and not ISO.match(e[c]):
            er.append(f"{prefixo}: {c} fora do formato ISO com fuso (ex.: 2027-05-12T19:00:00-03:00)")
    if e.get("inicio") and e.get("fim") and ISO.match(e["inicio"]) and ISO.match(e["fim"]):
        if dt.datetime.fromisoformat(e["fim"].replace("Z", "+00:00")) < dt.datetime.fromisoformat(e["inicio"].replace("Z", "+00:00")):
            er.append(f"{prefixo}: fim anterior ao início")
    if e.get("modo") and e["modo"] not in MODOS_EVENTO:
        er.append(f"{prefixo}: modo inválido '{e['modo']}'")
    if e.get("selo") and e["selo"] not in SELOS:
        er.append(f"{prefixo}: selo inválido '{e['selo']}'")
    if e.get("link") and not url_ok(e["link"]):
        er.append(f"{prefixo}: link inválido")
    if e.get("verificado_em") and not DATA.match(e["verificado_em"]):
        er.append(f"{prefixo}: verificado_em deve ser AAAA-MM-DD")
    if exigir_cidade and e.get("modo") in ("presencial", "hibrido") and not e.get("cidade"):
        er.append(f"{prefixo}: presencial/híbrido exige 'cidade' (Cidade/UF)")
    return er


def cmd_validar(_a):
    erros, avisos = problemas_base()
    for a in avisos:
        print("AVISO:", a)
    for e in erros:
        print("ERRO: ", e)
    f, ev = carregar(FONTES), carregar(EVENTOS)
    print(f"\nfontes.json: {len(f)} fontes | eventos.json: {len(ev)} eventos | "
          f"{len(erros)} erro(s), {len(avisos)} aviso(s)")
    return 1 if erros else 0


# ------------------------------------------------------- ingerir fontes
def proximo_id_fonte(fontes):
    n = max((int(m.group(1)) for x in fontes if (m := re.search(r"(\d+)$", x["id"]))), default=0)
    return n + 1


def cmd_ingerir_fontes(a):
    fontes = carregar(FONTES)
    cand = ler_entrada(a.arquivo)
    verticais = {x["vertical"] for x in fontes}
    formatos = {x["formato"] for x in fontes}
    por_url = {chave_url(x.get("url")): x for x in fontes if x.get("url")}
    por_nome = {chave_nome(x["instituicao"]): x for x in fontes}
    prox = proximo_id_fonte(fontes)
    novos, rel = [], []
    for i, c in enumerate(cand, 1):
        c = {k: (v.strip() if isinstance(v, str) else v) for k, v in c.items()}
        rot = f"#{i} {c.get('instituicao') or '(sem nome)'}"
        faltam = [k for k in OBRIG_FONTE if not c.get(k)]
        if faltam:
            rel.append(("REJEITADA", rot, f"campos obrigatórios ausentes: {', '.join(faltam)}"))
            continue
        c.setdefault("certificado", "A confirmar")
        c["destaque"] = bool_campo(c.get("destaque", False))
        if c["selo"] not in SELOS:
            rel.append(("REJEITADA", rot, f"selo inválido '{c['selo']}' (use {sorted(SELOS)})"))
            continue
        if c["modo"] not in MODOS_FONTE:
            rel.append(("REJEITADA", rot, f"modo inválido '{c['modo']}'"))
            continue
        if c["certificado"] not in CERTIFICADOS:
            rel.append(("REJEITADA", rot, f"certificado inválido '{c['certificado']}'"))
            continue
        if not url_ok(c["url"]):
            rel.append(("REJEITADA", rot, "url inválida (precisa começar com http/https)"))
            continue
        if c["vertical"] not in verticais and not a.aceitar_vertical_nova:
            rel.append(("REJEITADA", rot, f"vertical nova '{c['vertical']}' (use --aceitar-vertical-nova ou ajuste)"))
            continue
        k = chave_url(c["url"])
        if k in por_url:
            rel.append(("DUPLICADA", rot, f"mesma URL de {por_url[k]['id']} ({por_url[k]['instituicao']})"))
            continue
        if chave_nome(c["instituicao"]) in por_nome:
            ex = por_nome[chave_nome(c["instituicao"])]
            rel.append(("REVISAR", rot, f"mesma instituição de {ex['id']} com URL diferente: confirme se é outra fonte; adicionada mesmo assim"))
        aviso = ""
        if c["formato"] not in formatos:
            aviso = f" (formato novo '{c['formato']}')"
        reg = {k2: c.get(k2) for k2 in CAMPOS_FONTE if k2 != "id"}
        reg = {"id": f"NOVO-{prox:03d}", **reg}
        prox += 1
        novos.append(reg)
        por_url[k] = reg
        por_nome[chave_nome(reg["instituicao"])] = reg
        rel.append(("ADICIONADA", rot, f"{reg['id']}{aviso}"))
    return fechar_ingestao("fontes", a, rel, novos, fontes, FONTES)


# ------------------------------------------------------ ingerir eventos
def cmd_ingerir_eventos(a):
    fontes, eventos = carregar(FONTES), carregar(EVENTOS)
    ids = {x["id"] for x in fontes}
    cand = ler_entrada(a.arquivo)
    n = max((int(m.group(1)) for e in eventos if (m := re.search(r"(\d+)$", e["id"]))), default=0)
    existentes = {(e["fonte_id"], chave_nome(e["titulo"]), e["inicio"][:10]) for e in eventos}
    novos, rel = [], []
    for i, c in enumerate(cand, 1):
        c = {k: (v.strip() if isinstance(v, str) else v) for k, v in c.items() if v not in (None, "")}
        rot = f"#{i} {c.get('titulo') or '(sem título)'}"
        er = erros_evento(c, ids, prefixo="")
        if er:
            rel.append(("REJEITADO", rot, "; ".join(x.lstrip(": ") for x in er)))
            continue
        k = (c["fonte_id"], chave_nome(c["titulo"]), c["inicio"][:10])
        if k in existentes:
            rel.append(("DUPLICADO", rot, "já existe evento da mesma fonte, título e data"))
            continue
        n += 1
        reg = {"id": f"evt-{n:04d}", **c}
        novos.append(reg)
        existentes.add(k)
        rel.append(("ADICIONADO", rot, reg["id"]))
    return fechar_ingestao("eventos", a, rel, novos, eventos, EVENTOS)


def fechar_ingestao(tipo, a, rel, novos, base, destino):
    cont = {}
    for st, rot, msg in rel:
        cont[st] = cont.get(st, 0) + 1
        print(f"{st:<10} {rot} — {msg}")
    print(f"\nResumo ({tipo}):", ", ".join(f"{k}={v}" for k, v in sorted(cont.items())) or "nada")
    if not a.aplicar:
        print("Simulação: nada gravado. Rode de novo com --aplicar para gravar.")
        return 0
    if novos:
        gravar(destino, base + novos)
        print(f"Gravado {destino.name}: +{len(novos)} registro(s).")
    reg = RAIZ / "registros" / f"{dt.date.today().isoformat()}_ingestao_{tipo}.md"
    linhas = [f"# Ingestão de {tipo} — {dt.datetime.now().isoformat(timespec='seconds')}",
              f"Arquivo de entrada: `{a.arquivo}`", "", "| Situação | Item | Detalhe |", "|---|---|---|"]
    linhas += [f"| {s} | {r.replace('|', '/')} | {m.replace('|', '/')} |" for s, r, m in rel]
    ant = reg.read_text(encoding="utf-8") + "\n\n" if reg.exists() else ""
    reg.write_text(ant + "\n".join(linhas) + "\n", encoding="utf-8")
    print(f"Registro: {reg.relative_to(RAIZ)}")
    return 0


# ----------------------------------------------------------- sincronizar
def cmd_sincronizar(_a):
    f = carregar(FONTES)
    n = len(f)
    on = sum(1 for x in f if x["modo"] == "online")
    pres = n - on
    hoje = dt.date.today().isoformat()
    alt = []
    rd = RAIZ / "README.md"
    t = rd.read_text(encoding="utf-8")
    t2 = re.sub(r"`fontes\.json`: \d+ fontes", f"`fontes.json`: {n} fontes", t)
    if t2 != t:
        rd.write_text(t2, encoding="utf-8"); alt.append("README.md")
    ll = RAIZ / "llms.txt"
    t = ll.read_text(encoding="utf-8")
    t2 = re.sub(r"traz \d+ fontes de programação \(\d+ online, \d+ presenciais\)",
                f"traz {n} fontes de programação ({on} online, {pres} presenciais)", t)
    if t2 != t:
        ll.write_text(t2, encoding="utf-8"); alt.append("llms.txt")
    sm = RAIZ / "sitemap.xml"
    t = sm.read_text(encoding="utf-8")
    t2 = re.sub(r"<lastmod>[^<]*</lastmod>", f"<lastmod>{hoje}</lastmod>", t)
    if t2 != t:
        sm.write_text(t2, encoding="utf-8"); alt.append("sitemap.xml")
    print(f"Contagens: {n} fontes ({on} online, {pres} presenciais). Atualizados: {', '.join(alt) or 'nenhum (já em dia)'}")
    return 0


# ----------------------------------------------------------- checar links
def cmd_checar_links(a):
    fontes = carregar(FONTES)
    alvo = fontes[-a.ultimas:] if a.ultimas else fontes
    ruins = 0
    for x in alvo:
        u = x.get("url")
        if not u:
            continue
        try:
            rq = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 eventos-industriais-checker"})
            with urllib.request.urlopen(rq, timeout=15) as r:
                cod = r.status
        except urllib.error.HTTPError as e:
            cod = e.code
        except Exception as e:  # rede, TLS, timeout
            cod = f"falha ({type(e).__name__})"
        ok = isinstance(cod, int) and cod < 400
        ruins += 0 if ok else 1
        print(f"{'OK ' if ok else 'RUIM'} {cod}  {x['id']}  {u}")
    print(f"\n{ruins} link(s) com problema (403/429 costumam ser bloqueio de robô, não link quebrado).")
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    sp.add_parser("validar").set_defaults(fn=cmd_validar)
    for nome, fn in (("ingerir-fontes", cmd_ingerir_fontes), ("ingerir-eventos", cmd_ingerir_eventos)):
        s = sp.add_parser(nome)
        s.add_argument("arquivo")
        s.add_argument("--aplicar", action="store_true")
        s.add_argument("--aceitar-vertical-nova", action="store_true")
        s.set_defaults(fn=fn)
    sp.add_parser("sincronizar").set_defaults(fn=cmd_sincronizar)
    s = sp.add_parser("checar-links")
    s.add_argument("--ultimas", type=int, default=0, help="checa só as N últimas fontes")
    s.set_defaults(fn=cmd_checar_links)
    a = p.parse_args()
    sys.exit(a.fn(a))


if __name__ == "__main__":
    main()
