# Proposta de esquema v2 (NÃO aplicada — `fontes.json` e `eventos.json` seguem no formato atual)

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
