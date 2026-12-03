# Páginas Especialistas e Histórico (03/12/2026)
- index.html: duas abas novas, filtro de situação no histórico, busca por nome/empresa/tema nos especialistas, texto na aba Sobre; dados carregados de especialistas.json e historico.json (opcionais: sem eles a página funciona como antes).
- Dados: +12 eventos encerrados (ingeridos e arquivados), +21 especialistas (lote 2). Conexão CBIC (01/12/2026) foi arquivada automaticamente.
- Teste: node --check e execução das 5 abas com os dados reais em DOM simulado (agenda 30, fontes 180, especialistas 38, histórico 13, busca 'cigre' = 4). Sem teste visual em navegador.
