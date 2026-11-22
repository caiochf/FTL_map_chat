# Dados da aplicação

Esta pasta contém os arquivos consumidos diretamente pela aplicação:

| Arquivo | Conteúdo |
| --- | --- |
| `municipios_sp.parquet` | Limites dos 645 municípios de São Paulo, extraídos da malha municipal de 2025. |
| `infosiga.parquet` | Registros georreferenciados do Infosiga. |
| `ssp.csv` | Estatísticas municipais da SSP. |
| `noticias.csv` | Notícias classificadas para o RAG. |
| `taxonomia.csv` | Correspondência entre os tópicos e as classificações das fontes. |

Os arquivos geográficos originais eram GeoJSON/Shapefile e foram convertidos
para GeoParquet com compressão Zstandard. Essa conversão altera apenas o formato
de armazenamento; as linhas, atributos, geometrias e o CRS usados nos filtros
foram preservados.

Antes de tornar o repositório público, confirme as licenças e os termos de
redistribuição de cada fonte.

O notebook original e o script usado para gerar estes arquivos foram mantidos
fora da pasta de publicação, pois não são necessários para executar o app.


