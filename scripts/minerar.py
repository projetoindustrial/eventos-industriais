#!/usr/bin/env python3
"""Minera PDFs/TXT/JSON/CSV/MD atrás de links e domínios e compara com fontes.json.

Uso (na raiz do repositório):
  python3 scripts/minerar.py ARQ1 ARQ2 ... [--saida staging/mineracao_AAAA-MM-DD]

Saídas (em --saida):
  dominios.csv          um domínio por linha: situação, menções, arquivos, páginas, nome provável, exemplos de URL
  candidatos_auto.json  esqueleto no formato de `ingerir-fontes` SÓ dos domínios novos de tipo 'candidato'
                        (instituicao/vertical/formato precisam de revisão humana antes de ingerir)
  resumo.md             contagens e lista curta para revisão

Classificação do domínio:
  ja_cadastrado  host já aparece em fontes.json ou eventos.json
  plataforma     inscrição/ingressos/redes (Even3, Sympla, Instagram…): nunca é organizador
  imprensa       notícia/agregador/blog: serve de pista, não de fonte
  referencia     buscadores, normas, repositórios, dados abertos etc.
  candidato      resto: provável instituição, feira ou empresa organizadora

Só biblioteca padrão + `pdftotext` (poppler) para PDFs; cai para pypdf se faltar.
URLs quebradas em fim de linha em PDF são religadas por heurística; por isso o resultado
principal é por DOMÍNIO (o início da URL, que não quebra), e o caminho completo é só evidência.
"""
import argparse, csv, json, re, subprocess, sys, datetime as dt
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

RAIZ = Path(__file__).resolve().parent.parent

PLATAFORMAS = {"even3.com.br", "sympla.com.br", "instagram.com", "linkedin.com", "facebook.com", "youtube.com",
               "youtu.be", "wa.me", "whatsapp.com", "twitter.com", "x.com", "eventbrite.com", "eventbrite.com.br",
               "doity.com.br", "zoom.us", "teams.microsoft.com", "calameo.com", "issuu.com", "scribd.com",
               "pt.scribd.com", "blob.core.windows.net", "storsitesenai.blob.core.windows.net", "airmeet.com",
               "uff.br"}
IMPRENSA = {"poder360.com.br", "portalradar.com.br", "newspulpaper.com", "campoenegocios.com", "pv-magazine-brasil.com",
            "canalsolar.com.br", "agenciainfra.com", "kravion.com.br", "solarprime.com.br", "pratyc.com",
            "portalsolar.com.br", "brasilinovador.com.br", "correiomecanico.com.br", "semlimitesnews.com.br",
            "revistaamazonia.com.br", "cksonline.com.br", "expansao.co", "jornalopoder.com.br", "opoder.com.br",
            "kingmarketing.com.br", "wavecenografia.com.br", "pmrun.com.br", "sydle.com", "digitevent.com",
            "inovafarma.com.br", "fornecedores.ind.br", "mapadasfeiras.com.br", "foconacional.com.br",
            "brasil61.com", "saneamentopro.com.br", "gsgsolucoes.com.br", "vdma.eu", "netzerocompare.com",
            "exposignal.com", "estagioonline.com", "xpi.com.br", "bv.com.br", "valor.com.br", "avozdaindustria.com.br"}
REFERENCIA = {"google.com", "wikipedia.org", "gov.br", "mapaosc.ipea.gov.br", "sciencedirect.com", "doi.org",
              "springer.com", "iso.org", "asq.org", "cage.fazenda.rs.gov.br", "apta.sp.gov.br",
              "imprensaoficial.ms.gov.br", "bancopopular.fi.cr", "waset.org"}

URL_RE = re.compile(r"https?://[^\s<>\"')\]]+", re.I)
BARE_RE = re.compile(r"\b((?:[a-z0-9-]+\.)+(?:org\.br|com\.br|gov\.br|edu\.br|ind\.br|net\.br|org|com|net|edu|eu|energy|global|app|io))\b(?:/[^\s<>\"')\]]*)?", re.I)
NAME_RE = re.compile(r"(?:^|\s)(?:\[\d+\]\s*)?([A-ZÀ-Ú][\wÀ-ú&./+()\- ]{1,50}?)\s+[—–-]\s+[^—–\n]{3,160}?(?:-\s*)?URL:\s*$", re.M)
TLD_OK = re.compile(r"\.(br|org|com|net|edu|eu|energy|global|io|app)$", re.I)
EXT_FALSE = (".pdf", ".json", ".csv", ".txt", ".md", ".py", ".js", ".png", ".jpg", ".xlsx", ".docx", ".zip")


def texto_de(p: Path):
    """Devolve lista de (pagina|None, texto)."""
    suf = p.suffix.lower()
    if suf == ".pdf":
        try:
            out = subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True, check=True).stdout
            return [(i + 1, t) for i, t in enumerate(out.split("\f")) if t.strip()]
        except Exception:
            from pypdf import PdfReader
            return [(i + 1, pg.extract_text() or "") for i, pg in enumerate(PdfReader(str(p)).pages)]
    return [(None, p.read_text(encoding="utf-8", errors="replace"))]


def religar(texto):
    """Religa URLs quebradas em fim de linha de PDF: linha termina em URL longa e a próxima começa colada."""
    linhas = texto.split("\n")
    out, i = [], 0
    while i < len(linhas):
        ln = linhas[i].rstrip()
        while i + 1 < len(linhas) and "http" in ln and len(ln) >= 88 and not ln.endswith((" ", ".", ",", ";")) \
                and re.match(r"^[\w%/._~#?=&\-]+", linhas[i + 1].lstrip()) and " " not in ln.split("http")[-1]:
            nxt = linhas[i + 1].strip().split(" ")[0]
            ln += nxt
            rest = linhas[i + 1].strip()[len(nxt):]
            i += 1
            if rest.strip():
                ln += " " + rest.strip()
                break
        out.append(ln)
        i += 1
    return "\n".join(out)


def host_de(u):
    try:
        h = urlsplit(u if "://" in u else "http://" + u).netloc.lower().split(":")[0]
    except ValueError:
        return None
    h = h.removeprefix("www.").removeprefix("www1.")
    return h if h and "." in h and TLD_OK.search(h) and not h.endswith(EXT_FALSE) else None


def raiz(h):
    p = h.split(".")
    if len(p) >= 3 and ".".join(p[-2:]) in ("com.br", "org.br", "gov.br", "edu.br", "ind.br", "net.br"):
        return ".".join(p[-3:])
    return ".".join(p[-2:])


def em_lista(h, conj):
    return h in conj or raiz(h) in conj or any(h.endswith("." + c) for c in conj)


def classificar(h, conhecidos):
    if raiz(h) in conhecidos or h in conhecidos:
        return "ja_cadastrado"
    if em_lista(h, PLATAFORMAS):
        return "plataforma"
    if em_lista(h, IMPRENSA):
        return "imprensa"
    if em_lista(h, REFERENCIA) and h != "gov.br":
        return "referencia"
    return "candidato"


def nome_do_dominio(h):
    base = raiz(h).split(".")[0]
    return base.upper() if len(base) <= 6 else base.capitalize()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arquivos", nargs="+")
    ap.add_argument("--saida", default=str(RAIZ / "staging" / f"mineracao_{dt.date.today().isoformat()}"))
    a = ap.parse_args()
    saida = Path(a.saida)
    saida.mkdir(parents=True, exist_ok=True)

    conhecidos = set()
    for nome in ("fontes.json", "eventos.json"):
        for x in json.loads((RAIZ / nome).read_text(encoding="utf-8")):
            for c in ("url", "link"):
                if x.get(c):
                    h = host_de(x[c])
                    if h:
                        conhecidos.add(raiz(h))
                        conhecidos.add(h)

    dom = defaultdict(lambda: {"mencoes": 0, "arqs": set(), "pags": set(), "urls": set(), "nomes": defaultdict(int), "bare": 0})
    for caminho in a.arquivos:
        p = Path(caminho)
        for pag, txt in texto_de(p):
            txt = religar(txt)
            for m in NAME_RE.finditer(txt):
                pass
            vistos_pos = []
            for m in URL_RE.finditer(txt):
                u = m.group(0).rstrip(".,;:)")
                h = host_de(u)
                if not h:
                    continue
                d = dom[h]
                d["mencoes"] += 1; d["arqs"].add(p.name); d["urls"].add(u)
                if pag: d["pags"].add(f"{p.name[:18]}:{pag}")
                vistos_pos.append((m.start(), m.end()))
                ini = max(0, m.start() - 170)
                ctx = txt[ini:m.start()].replace("\n", " ")
                mm = re.search(r"(?:\[\d+\]\s*)?([A-ZÀ-Ú][\wÀ-ú&./+()\-]*(?: [\wÀ-ú&./+()\-]+){0,5}) [—–] [^—–]{3,140}$", ctx)
                if mm:
                    d["nomes"][mm.group(1).strip()] += 1
            for m in BARE_RE.finditer(txt):
                if any(s <= m.start() < e for s, e in vistos_pos):
                    continue
                h = host_de(m.group(0))
                if not h or "@" in txt[max(0, m.start() - 1):m.start()]:
                    continue
                d = dom[h]
                d["mencoes"] += 1; d["bare"] += 1; d["arqs"].add(p.name)
                if pag: d["pags"].add(f"{p.name[:18]}:{pag}")

    linhas, cand = [], []
    for h, d in sorted(dom.items(), key=lambda kv: -kv[1]["mencoes"]):
        st = classificar(h, conhecidos)
        nome = max(d["nomes"], key=d["nomes"].get) if d["nomes"] else ""
        linhas.append(dict(dominio=h, situacao=st, mencoes=d["mencoes"], so_dominio_sem_url=int(d["mencoes"] == d["bare"]),
                           arquivos=" | ".join(sorted(d["arqs"])), paginas=len(d["pags"]), nome_provavel=nome,
                           exemplo_url=sorted(d["urls"], key=len)[0] if d["urls"] else ""))
        if st == "candidato":
            cand.append(dict(instituicao=nome or nome_do_dominio(h), tema="REVISAR", vertical="REVISAR", formato="Webinar/Evento",
                             modo="online", selo="verificar", certificado="A confirmar",
                             url=sorted(d["urls"], key=len)[0] if d["urls"] else f"https://{h}/", destaque=False,
                             _mencoes=d["mencoes"], _dominio=h))
    with (saida / "dominios.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(linhas[0].keys()))
        w.writeheader(); w.writerows(linhas)
    (saida / "candidatos_auto.json").write_text(json.dumps(cand, ensure_ascii=False, indent=1), encoding="utf-8")
    cont = defaultdict(int)
    for l in linhas:
        cont[l["situacao"]] += 1
    resumo = [f"# Mineração — {dt.datetime.now().isoformat(timespec='seconds')}", "",
              f"Arquivos: {', '.join(Path(x).name for x in a.arquivos)}", "",
              "| Situação | Domínios |", "|---|---|"] + [f"| {k} | {v} |" for k, v in sorted(cont.items())]
    resumo += ["", "## Candidatos (mais citados primeiro)", ""]
    resumo += [f"- {c['_dominio']} — {c['instituicao']} ({c['_mencoes']}x)" for c in cand[:80]]
    (saida / "resumo.md").write_text("\n".join(resumo) + "\n", encoding="utf-8")
    print(f"{len(linhas)} domínios: " + ", ".join(f"{k}={v}" for k, v in sorted(cont.items())))
    print(f"Saída: {saida.relative_to(RAIZ) if saida.is_relative_to(RAIZ) else saida}")


if __name__ == "__main__":
    main()
