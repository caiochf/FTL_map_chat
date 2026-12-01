# Roteiro de 5 minutos — alinhado aos critérios de avaliação

## 0:00–0:30 — Slide 1: proposta

“O Atlas SP é um RAG geoespacial para segurança pública. O usuário desenha uma
área, seleciona o período e conversa com três fontes de dados. O objetivo é
tornar a análise espacial acessível sem esconder a escala e as limitações de
cada fonte.”

**Critérios cobertos:** apresentação, contexto e problema.

## 0:30–1:10 — Slide 2: novidade e originalidade

“O mapa não é somente uma saída visual: ele define o universo da consulta. O
diferencial da implementação é combinar seleção espacial, RAG com fontes em
escalas diferentes e funções do agente que alteram apenas a visualização. Não
afirmo que chat com mapas seja inédito; a originalidade está na arquitetura
aplicada e na disciplina espacial. O padrão pode ser replicado em outro
território trocando malha, taxonomia e adaptadores.”

**Critério coberto:** novidade, diferenciação, valor e replicabilidade.

## 1:10–1:55 — Slide 3: aspectos técnicos

“As operações que exigem precisão são determinísticas: interseção espacial,
ponto no polígono, anos e classificações. O Gemini é usado onde agrega valor:
classificar a intenção, sintetizar e acionar funções. GeoParquet reduz o custo
de carregamento e o contexto compacto reduz tokens. Um vector database foi
considerado para evolução documental, mas os filtros estruturados são mais
auditáveis para esta primeira versão.”

**Critério coberto:** complexidade, escolhas justificadas, alternativas,
robustez e conhecimento técnico.

## 1:55–2:35 — Slide 4: tecnologias espaciais

“O projeto combina OpenStreetMap, a malha municipal do IBGE, GeoPandas, Shapely
e Folium. O Infosiga possui latitude e longitude; SSP e notícias são municipais.
Por isso, pontos e mapas de calor só ficam disponíveis para dados com posição
exata. Fontes municipais são representadas por município, evitando falsa
precisão.”

**Critério coberto:** GIS, dados geoespaciais, análise espacial, escala e uso
efetivo de tecnologias espaciais.

## 2:35–3:20 — Slide 5: implementação e disponibilização

“A solução está operacional no Streamlit Cloud. O código está versionado no
GitHub, possui integração contínua, testes dos contratos dos dados,
documentação, exportação do recorte e relatório da conversa. Assim, o fluxo
pode ser demonstrado de ponta a ponta e atualizado por novos pushes.”

**Critério coberto:** implementação, GitHub, CI/CD, hospedagem e documentação.

## 3:20–4:10 — Slide 6: viabilidade

“A aplicação usa uma infraestrutura simples: Streamlit Cloud, arquivos
GeoParquet/CSV e chave do próprio usuário. Os adaptadores isolam as fontes e a
taxonomia é editável, facilitando manutenção. As limitações são explícitas:
cobertura e atualização das bases, ruído nas notícias e necessidade de conferir
sínteses da LLM. Os próximos passos são automatizar atualizações e avaliar as
respostas sistematicamente.”

**Critério coberto:** realismo, sustentabilidade, limitações e evolução.

## 4:10–5:00 — Slide 7: síntese e demonstração

“Em resumo, o Atlas SP apresenta novidade aplicada, escolhas técnicas
auditáveis, uso central de tecnologias espaciais, implementação pública e uma
arquitetura viável. O resultado é uma forma mais acessível de transformar dados
públicos em análise territorial. O QR code abre a aplicação.”

Encerre com: **“Do mapa à decisão, em uma conversa.”**

## Perguntas prováveis da banca

- **O que diferencia o projeto de um chatbot comum?** O recorte espacial define
  a recuperação, as fontes preservam suas escalas e o agente opera funções no
  mapa sem alterar os dados filtrados.
- **Por que não usar apenas um vector database?** Dados estruturados e espaciais
  pedem filtros determinísticos. Embeddings podem complementar a busca textual,
  mas não substituem `within`, `intersects`, ano e taxonomia.
- **Como mede confiabilidade?** Nesta versão, por contratos de dados, filtros
  reproduzíveis e exportação das evidências. Avaliação sistemática das respostas
  é o próximo passo declarado.
- **Qual é a principal limitação?** A qualidade e atualização das fontes e a
  necessidade de conferência das sínteses da LLM.
- **É replicável?** Sim. Malha, taxonomia e adaptadores são substituíveis.
