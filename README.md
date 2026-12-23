# eventos-industriais

Agenda de palestras, webinars e treinamentos de formação técnica para a indústria brasileira, com as fontes que os promovem. Cada item mostra um selo de acesso: Gratuito, Inscrição, Seletivo, Restrito ou A verificar.

Site: https://projetoindustrial.github.io/eventos-industriais/

## Arquivos
- `index.html`: página única (Agenda, Fontes, Sobre).
- `fontes.json`: 180 fontes de programação (instituição, tema, vertical, formato, selo de acesso, link).
- `eventos.json`: eventos com data. Começa vazio e é preenchido por rodadas de coleta.

## Formato de `eventos.json`
```json
[{
  "id": "evt-0001",
  "fonte_id": "ID da fonte em fontes.json",
  "titulo": "Nome do evento",
  "inicio": "2026-11-20T19:00:00-03:00",
  "fim": "2026-11-20T20:30:00-03:00",
  "modo": "online",
  "cidade": "Cidade/UF (só presencial ou híbrido)",
  "link": "https://página-do-evento",
  "selo": "gratuito",
  "vertical": "Automação",
  "verificado_em": "2026-11-18"
}]
```
`modo`: online, presencial ou hibrido. `selo`: gratuito, inscricao, seletivo, restrito, pago ou verificar. Eventos passados somem da Agenda sozinhos.

Nomes e links pertencem às instituições citadas. Confirme data, horário e vagas na página oficial.

## Atualização
Veja `ROTINA.md`: ingestão de candidatos a fontes e eventos (`scripts/rotina.py`), validação e registro de cada rodada em `registros/`.

## Licença

- **Código** (páginas, scripts e estilos): licença MIT, ver [LICENSE](LICENSE).
- **Organização, seleção e textos próprios** do projeto: Creative Commons Atribuição-CompartilhaIgual 4.0 Internacional (CC BY-SA 4.0), ver [LICENSE-CONTEUDO](LICENSE-CONTEUDO). Como citar: projetoindustrial, eventos-industriais, 2026, https://github.com/projetoindustrial/eventos-industriais
- **Conteúdo de terceiros** (dados, marcas, imagens, fontes tipográficas): pertence aos respectivos titulares e segue as licenças de origem; confirme-a na fonte antes de reutilizar. As fontes tipográficas mantêm os arquivos de licença da pasta `fonts/`.
- **Lista de material de terceiros**: ver [THIRD_PARTY.md](THIRD_PARTY.md).

<!-- relacionados:inicio -->
## Relacionados

- [IndústriaEDU](https://projetoindustrial.github.io/industriaedu/): trilhas, perfis CNCT e empresas
- [Catálogo de cursos gratuitos](https://projetoindustrial.github.io/catalogo-cursos-gratuitos/): cursos gratuitos em 62 trilhas
- [Portal Rede Federal](https://projetoindustrial.github.io/portal-rede-federal/): cursos e instituições da Rede Federal EPCT
- [Painel de Vagas](https://projetoindustrial.github.io/vagas/): vagas e canais de candidatura do setor

Índice geral: [Projeto Industrial](https://projetoindustrial.github.io/)
<!-- relacionados:fim -->
