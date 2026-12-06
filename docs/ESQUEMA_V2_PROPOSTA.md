# Esquema v2 — APLICADO em 01/12/2026 (campos opcionais; a página atual não mudou)

Motivo: os relatórios trazem mais dados do que o esquema atual guarda (organizador x apoiador x plataforma, edição, preço, carga horária, especialistas, histórico, evidência).

Princípio: só **acrescentar campos opcionais**. A página atual (`index.html`) ignora campos desconhecidos, então nada quebra e a migração pode ser gradual.

## fontes.json (campos novos, todos opcionais)
`tipo` (organizador | plataforma | agregador | imprensa), `dominios_alternativos` (ex.: abramanoficial.org.br), `escopo` (nacional | regional | internacional), `verificado_em`, `evidencia` (arquivo de origem + página), `status_url` (ok | quebrada | bloqueio_robo | sem_url).

## eventos.json (campos novos, todos opcionais)
`tipo` (feira | congresso | seminário | webinar | curso | treinamento), `edicao`, `organizador_id`, `apoiadores[]`, `preco`, `carga_horaria`, `certificado`, `status` (futuro | realizado | cancelado | adiado), `evidencia`.

## Arquivos novos
- `especialistas.json`: nome, vínculo e data da evidência, `evento_id`/`fonte_id`, papel (palestrante, instrutor, moderador), URL da evidência. Regra herdada dos relatórios: nunca inferir vínculo atual de evento passado.
- `historico.json`: eventos já realizados, cancelados ou adiados, preservados em vez de apagados.
- `origens.json`: um registro por relatório/lote recebido (arquivo, data, hash, itens gerados), ligando cada registro à sua evidência.

## Migração (sem risco)
1. `rotina.py validar` passa a aceitar os campos novos (lista branca).
2. `ingerir-*` aceita colunas novas quando presentes.
3. Páginas novas (especialistas, histórico) são opcionais e só depois ligadas ao `index.html`.

## Situação em 01/12/2026
- `rotina.py validar` checa os campos opcionais (enums de `tipo`, `escopo`, `status_url`, `status`), avisa campo desconhecido e confere `evento_id` dos especialistas.
- `ingerir-fontes` e `ingerir-eventos` aceitam os campos novos (listas em CSV separadas por `;`).
- Novos comandos: `ingerir-especialistas`, `registrar-origem`, `arquivar` (move eventos encerrados para `historico.json`).
- Dados: `especialistas.json` (17, do CSV enviado; vínculo só na data da evidência), `origens.json` (7 arquivos recebidos, com SHA-256), `historico.json` ainda não criado (nenhum evento encerrado). 12 fontes com `dominios_alternativos`; eventos do lote 1 e 2 com `status` e `evidencia`.
- `index.html` não foi alterado: ele ignora os campos novos. Páginas de especialistas e histórico ficam como etapa futura.

## Páginas novas no site (03/12/2026)
- Abas **Especialistas** (21 nomes, todos com evidência e data de vínculo) e **Histórico** (13 eventos encerrados, agrupados por ano; filtro de situação: realizado, cancelado, adiado).
- Fora do ar por falta de data ou de URL de evidência (não entraram em especialistas.json): palestrantes do Congresso SST 2026 e do CBTox (sem data), palestrantes dos relatórios da ISA, ABENS e ABEEólica (só domínio, sem URL), e o JSON do Parte 4 (sem URL por pessoa).
- Cancelados e adiados dos relatórios (20º Congresso da ABTB, junho/2024; Empower South America 2020) não entraram no histórico: o relatório dá só o mês ou o ano, e a rotina exige data completa. Cadastrar quando houver data.

## Campo `verificacao` nos eventos (05/12/2026)
Valores fixos: `pagina_oficial` (data e local lidos na página do evento), `catalogo_terceiro` (conferido só em catálogos ou notícias), `relatorio` (veio de relatório, ainda não conferido). `ingerir-eventos` grava `relatorio` por padrão. O site mostra o selo "Conferido na página oficial" nos eventos `pagina_oficial` (hoje 7 de 29).
