# Correções de 01/12/2026
- evt-0001, evt-0002, evt-0003 (IBP): cidade preenchida como Rio de Janeiro/RJ, conforme a agenda da ONIP e os relatórios (Seminário de Gás Natural, Rio Pipeline & Logistics, OTC Brasil).
- NOVO-005 (AWS Treina): URL preenchida a partir do relatório (awstreinabrasil.ontidwit.com/InstitutoGabrielGastal).
- NOVO-014 (Fracttal): URL preenchida em rodada anterior (fracttal.com/pt-br/webinar).
- Ainda sem URL: NOVO-006 (Chemours; só há notícia de blog, não página oficial) e NOVO-023 (Comunidade Indústria 4.0).

## Atualização do site (index.html) — 02/12/2026
- Texto da introdução: deixou de dizer que a agenda estava vazia; agora descreve a agenda com datas e as fontes.
- Legenda de selos: incluído "Pago" (usado em fontes e eventos, mas não explicado).
- Rodapé: mostra "Última verificação" a partir do maior verificado_em dos eventos (01/12/2026 hoje).
- Teste: sintaxe do script (node --check) e execução da lógica de carga com os dados reais num DOM simulado (31 eventos, 180 fontes). Não foi feito teste visual em navegador.
