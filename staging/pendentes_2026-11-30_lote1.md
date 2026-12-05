# Itens do lote 1 (30/11/2026) que NÃO entraram em eventos.json — e por quê

Origem: relatórios enviados em 30/11/2026 (3 PDFs de inteligência B2B, CSV/JSON "sprint1_base_inteligencia", partes 2–4 do JSON consolidado). Regra aplicada: evento só com página individual oficial, data e local confirmados; agenda geral, notícia de terceiros e agregador não bastam.

## Sem página individual oficial nos relatórios (promover quando houver)
- Intermach 2027 (13–16/07/2027, Joinville): só portais setoriais e homepage da Messe Brasil.
- Mec Show 2027 (03–05/08/2027): local não informado.
- Fenasan 2027 (26–28/10/2027): local de 2027 não explicitado.
- FIEE 2027 (14–17/09/2027, São Paulo): só fonte secundária com link; relatório diz validado no site oficial, mas sem a URL da página 2027.
- Mercopar 2027 (19–22/10/2027, Caxias do Sul): data só em diretório terceiro.
- Tubotech 2027, ABM Week 11, EXPOSIBRAM 2027, INDUSPAR 2027, METALURGIA/SIMPESC, BIM Fórum Conference 2027, IFAT Brasil 2027, Feicon, Automec, Agrishow, FIMMA, Fenasucro, Concrete Show, M&T Expo: aparecem só no JSON consolidado ou em calendário secundário (King Marketing), sem URL individual oficial confirmada.
- Autocom 2027, Congresso Brasileiro de Mineralogia e Metalurgia 2027: agregador, confiança BAIXA.
- Energy Summit 27 (22–24/06/2027, Rio): organizador não informado.
- FPSO Brazil Congress 2027, 8º Seminário de Corrosão ABRACO (09/12/2026): só agenda/fonte secundária.

## Cursos e turmas (não são palestra/webinar/evento): ficam como fonte, não como evento
- UniABNT (turmas dez/2026–jul/2027), SENAI Bahia 2027.1, SENAI-MG/SC/SP, IPETEC INO (23/01/2027), IMAM (dez/2026), ISA 62443, ABENDI IEQ 2027 etc. Se o escopo do site passar a incluir turmas com data, promover em lote com `ingerir-eventos`.

## Divergências entre os relatórios (resolver antes de publicar)
- Quantidade de questões CQE (160 vs 175): fora do escopo do site.
- Mercopar, ABM Week 11 e Intermach têm datas diferentes entre a parte 2/3 do JSON e os PDFs.
- Fenasan e Mec Show: datas confirmadas, local não.

## Fora do escopo do site
- Webinar WRI/LawInfra (01/12/2026), Tractian (03/12/2026), ABIMAQ (dez/2026): fonte do evento sem cadastro em fontes.json (WRI) ou página de hub (Tractian). Tractian já entrou como fonte.
- Especialistas (sprint1_especialistas_1_.csv, 16 nomes): o site não tem campo de especialista; mantidos no pacote de origem.
- Eventos fora do Brasil (Maintenance Poland, Mercury Training, WASET, AMPP): fora do escopo nacional.

## Atualização de 04/12/2026
- Brasil Oil & Gas Summit 2027 (Martin Group): RETIRADO da agenda. Não localizada página oficial nem data confirmada na busca. Volta quando houver página e data.
- iBEM27: título e setor corrigidos (é encontro de energia, não de manutenção). Data 24–26/02/2027 e local Salvador confirmados por notícia; site oficial pendente de leitura.
- Especialistas ligados ao Brasil Oil & Gas Summit (4, do CSV): permanecem em especialistas.json com evento_origem, mas o evento não está na agenda até ser confirmado.
- 05/12/2026: os 17 especialistas do CSV ligados ao Brasil Oil & Gas Summit 2027 foram RETIRADOS de especialistas.json (cópia em staging/especialistas_retirados_2026-12-05.csv). Motivo: a única evidência era brasiloilandgassummit.com (do CSV), que duas buscas não confirmaram. Restaurar com `ingerir-especialistas` quando houver página aberta com os palestrantes e a data.
