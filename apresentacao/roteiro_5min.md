# Roteiro de apresentação — Atlas SP (5 minutos)

## 0:00–0:30 — Slide 1: abertura

“O Atlas SP é uma aplicação de RAG geoespacial para segurança pública. A ideia
central é simples: o usuário seleciona uma área no mapa, escolhe o período e
conversa com os dados usando linguagem natural.”

## 0:30–1:05 — Slide 2: problema

“O problema não é a inexistência de dados. O problema é que eles estão
fragmentados e usam escalas diferentes. O Infosiga possui pontos exatos, a SSP
traz agregados municipais e as notícias são documentos associados a temas e
municípios. Consultar essas bases em conjunto normalmente exige conhecimento
de GIS, domínio das tabelas e várias ferramentas.”

## 1:05–1:50 — Slide 3: solução e fluxo

“A área desenhada identifica os municípios intersectados. A pergunta é
classificada em uma taxonomia de 29 tópicos e os mesmos filtros são aplicados às
três fontes. O Gemini recebe um contexto compacto e, quando precisa de detalhes,
consulta os dados completos por funções locais. Assim, reduzimos tokens sem
descartar os registros do recorte.”

## 1:50–2:35 — Slide 4: interface

“A interface mantém mapa, parâmetros e chat na mesma tela. Primeiro seleciono a
região e os anos. Depois faço uma pergunta ou uso um exemplo pronto. A resposta
aparece em streaming e a conversa continua sobre o mesmo recorte. Também posso
alterar as visualizações manualmente ou por comandos ao agente.”

Se houver tempo, faça uma demonstração curta usando o botão **Sinistros**.

## 2:35–3:25 — Slide 5: diferenciais

“O mapa não é somente uma ilustração: ele é parte da consulta. O projeto integra
fontes com escalas distintas e respeita essa granularidade — mapas de calor e
pontos só são habilitados quando existem coordenadas exatas. Além disso, o
agente consegue consultar os dados completos, alterar apenas a visualização e
exportar evidências sem modificar o recorte original.”

## 3:25–4:20 — Slide 6: implementação e viabilidade

“A aplicação foi implementada com Streamlit, Folium, GeoPandas, Shapely e
Gemini. Os dados foram organizados em GeoParquet e CSV. O projeto está no GitHub,
possui testes automáticos e foi publicado no Streamlit Cloud. A chave pode ser
fornecida por cada usuário, o que evita concentrar custos em uma única conta.
As limitações das fontes são apresentadas explicitamente.”

## 4:20–5:00 — Slide 7: fechamento

“Em resumo, o Atlas SP transforma dados públicos geoespaciais em uma experiência
de análise acessível e conversacional, mantendo rastreabilidade e respeitando a
escala espacial de cada fonte. A arquitetura pode ser adaptada a outras regiões,
temas e instituições. O QR code abre a aplicação para demonstração.”

Encerre com: **“Do mapa à decisão, em uma conversa.”**

## Respostas rápidas para perguntas da banca

- **Por que RAG?** Para ancorar a resposta nos dados filtrados e permitir
  consultas adicionais ao recorte completo.
- **Por que Gemini?** É o modelo adotado nesta primeira versão; a arquitetura
  permite trocar o provedor futuramente.
- **Como evita inventar posições?** Fontes municipais não habilitam pontos ou
  mapas de calor; são exibidas como distribuição por município.
- **Qual é a principal limitação?** Cobertura, atualização e qualidade das
  fontes originais, além da necessidade de validar sínteses geradas pela LLM.
- **É replicável?** Sim. A malha, a taxonomia e os adaptadores de fonte podem ser
  substituídos para outro território ou domínio.
