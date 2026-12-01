# Rotina de atualização — eventos-industriais

Objetivo: transformar candidatos a fontes (e, depois, eventos com data) em registros validados de `fontes.json` / `eventos.json`, sem duplicar, sem quebrar a página e deixando registro do que foi feito.

## Ciclo (a cada lote de candidatos)
1. **Entrada.** Coloque o lote em `staging/` (JSON ou CSV; modelos: `staging/candidatos_modelo.json|csv`). Campos obrigatórios: `instituicao, tema, vertical, formato, modo, selo, url`. Opcionais: `certificado` (padrão "A confirmar"), `destaque` (padrão false).
2. **Simulação.** `python3 scripts/rotina.py ingerir-fontes staging/NOME.json` — mostra o que seria ADICIONADO, DUPLICADO (mesma URL já cadastrada), REJEITADO (campo/enum inválido) ou REVISAR (mesma instituição, URL diferente). Nada é gravado.
3. **Aplicar.** Mesmo comando com `--aplicar`. Os IDs novos seguem `NOVO-###` (continua do maior número existente). Verticais inéditas exigem `--aceitar-vertical-nova` de propósito.
4. **Sincronizar.** `python3 scripts/rotina.py sincronizar` — atualiza a contagem de fontes em `README.md` e `llms.txt` e a data do `sitemap.xml`.
5. **Validar.** `python3 scripts/rotina.py validar` — deve terminar com 0 erros. O GitHub Actions repete essa checagem a cada push.
6. **(Opcional) Links.** `python3 scripts/rotina.py checar-links --ultimas N` — 403/429 costumam ser bloqueio de robô, não link quebrado.
7. **Publicar.** Commit + push na `main`; o GitHub Pages publica sozinho.
8. **Registro.** Cada `--aplicar` grava `registros/AAAA-MM-DD_ingestao_(fontes|eventos).md` com o resultado item a item.

## Eventos com data
Use `staging/eventos_modelo.json` e `ingerir-eventos`. Exige: `fonte_id` existente, `inicio` ISO com fuso, link individual do evento (não homepage nem agenda geral), `selo`, `verificado_em`, e `cidade` se presencial/híbrido. Eventos passados somem da Agenda sozinhos.

## Regras de curadoria (herdadas do relatório de auditoria)
- Homepage, agenda geral e catálogo são **fonte**, não evento. Evento só com página individual, data e local confirmados.
- Não apresentar data passada como oportunidade futura.
- Itens internacionais ficam fora do calendário nacional, salvo mudança de escopo.
- Na dúvida sobre o acesso, use `selo: verificar`.

## Valores aceitos
- `selo`: gratuito, inscricao, seletivo, restrito, pago, verificar
- `modo`: online, presencial, hibrido
- `certificado`: Sim, Não, Parcial, A confirmar, Declaração
- `formato` (existentes): Webinar/Evento, EAD + Webinar/Evento, Presencial

## Mineração de relatórios (achar mais fontes)
`python3 scripts/minerar.py ARQUIVOS... --saida staging/mineracao_AAAA-MM-DD` lê PDF (pdftotext), TXT, JSON, CSV e MD, extrai links e domínios, religa URLs quebradas em fim de linha de PDF e compara com `fontes.json`/`eventos.json`. Saídas: `dominios.csv` (situação: ja_cadastrado, plataforma, imprensa, referencia, candidato), `candidatos_auto.json` (esqueleto, exige revisão de nome/vertical) e `resumo.md`. Regras: plataforma de inscrição (Even3, Sympla) nunca é organizador; imprensa/agregador é pista, não fonte; domínio alternativo de instituição já cadastrada (ex.: abramanoficial.org.br = ABRAMAN) é revisado à mão. Depois da curadoria, o lote segue o ciclo normal (`ingerir-fontes`, `ingerir-eventos`).

## Esquema v2 (01/12/2026)
Campos opcionais em fontes e eventos, mais `especialistas.json`, `origens.json` e `historico.json`. Detalhes em `docs/ESQUEMA_V2_PROPOSTA.md`.
- `python3 scripts/rotina.py ingerir-especialistas ARQ.csv [--aplicar]` (colunas: nome, cargo, empresa, evento_origem, tema, data_evento, evidencia_url; exige evidencia_url; o vínculo vale só para a data da evidência).
- `python3 scripts/rotina.py registrar-origem ARQ... --data AAAA-MM-DD --nota "texto"` guarda o hash de todo relatório recebido (rodar em cada lote novo).
- `python3 scripts/rotina.py arquivar [--aplicar]` move eventos encerrados para `historico.json` (rodar de tempos em tempos).
