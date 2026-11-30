# Buscador do portal antigo (EDS) — AS IS

Task [#1384470](https://tfs.sgi.ms.gov.br/tfs/Global/XVIA/_workitems/edit/1384470). Fonte: código do EDS em
`D:\SETDIG\2026\Projetos\eds-gitlab`, lido em 30/11/2026.

## Como funciona

O cidadão digita na caixa de busca de www.ms.gov.br e cai em `/buscar/q=<termo>`. A página chama
`cms/servicos_busca/?search=<termo>` (`k0811-portal-unico/src/Pages/SearchService/index.tsx`), que usa o filtro
`k0802-admin/gerenciamento/filters/service_search_filter.py`. O filtro faz três tentativas, nesta ordem:

1. **Perfil.** Se o termo aparece no público do serviço ("Cidadão", "Empresa", "Servidor", "Gestão pública"), devolve
   só os serviços desse público.
2. **Trecho exato.** Procura o termo, como foi digitado, no título, no nome popular, na palavra-chave, no nome e na
   sigla do órgão e no tema. Diferencia acento: "certidao" não acha "certidão" nesta etapa.
3. **Sem acento.** Se nada veio, tenta de novo no título, no nome popular e na palavra-chave sem acento.

O resultado sai em **ordem alfabética do título** (`order_by('titulo')`), só com serviços ativos.

## Onde falha

| Problema | Exemplo real (Matomo, jun a nov/2026) |
|---|---|
| Não tem ranking: o serviço mais procurado fica onde a letra manda | "ipva" (9.841 visitas) traz os serviços de IPVA em ordem alfabética; a consulta de débito é a 7ª (tela real, 30/11/2026) |
| Não tolera erro de digitação | "indetidade", "bolitim de ocorrencia", "licenciamnto de veiculo" não trazem nada |
| Procura a frase inteira como um bloco | "pagar licenciamento", "2 via do rg", "matrícula escolar" não trazem nada |
| Sigla curta casa com qualquer palavra | "rg" casa com "outo**rg**a", "ene**rg**ia", "a**rg**…": a carteira de identidade fica fora dos 10 primeiros |
| Palavra comum devolve o catálogo inteiro | "de" traz serviço de todo tipo, em ordem alfabética |
| O perfil "vence" a busca | quem busca "empresa" recebe todos os serviços para empresa, não o que tem "empresa" no nome |

O teste lado a lado está em `buscar.py` e `gravar.mjs`; o placar e os vídeos ficam em `saida/<rodada>/`.
