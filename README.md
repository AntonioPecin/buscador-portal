# buscador-portal

Teste do buscador de serviços do portal: o **antigo** (EDS, www.ms.gov.br) contra o **novo** (portal X-VIA), com
buscas reais do cidadão. Atende o PBI [#1384469](https://tfs.sgi.ms.gov.br/tfs/Global/XVIA/_workitems/edit/1384469)
(pedido da Duda no alinhamento de 30/11/2026).

**Página publicada:** <https://fabioramos-02.github.io/buscador-portal/> (GitHub Pages do branch `master`; a raiz abre
a rodada mais recente). Rodada nova: `node gravar.mjs`, `python buscar.py`, `python pagina.py`, commit e push.

## Como rodar

```powershell
node gravar.mjs       # grava videos/<busca>-antigo|novo.webm e gravacoes.json (títulos lidos da tela); ~20 min
python buscar.py      # roda as buscas de casos.json e grava resultados.json
python pagina.py      # gera buscador.html da rodada mais recente
python -m pytest -q   # confere a regra do placar e a simulação do antigo
```

Python depende só de `requests`. O `gravar.mjs` usa o Playwright instalado em `../guia-carta-servico/node_modules`
e o Edge da máquina. O buscador novo é chamado no ambiente de desenvolvimento
(`xvia-api-gateway.dev.pgd.ms.gov.br/v1/services/search`, sem token). `pip install -r requirements.txt`.

**Uma pasta por rodada:** tudo de um dia de teste fica em `saida/AAAA-MM-DD/` (página, JSONs e `videos/`). Rodada
nova não apaga a anterior, e é isso que mostra se o buscador melhorou. Para mandar a alguém, mande a pasta da
rodada inteira: a página lê os vídeos pelo caminho relativo. `RODADA=AAAA-MM-DD` refaz uma rodada que já existe.

## O que cada arquivo é

| Arquivo | Para quê |
|---|---|
| `casos.json` | as 30 buscas, de onde vieram (Matomo) e o serviço esperado de cada uma |
| `gravar.mjs` | grava o vídeo de cada busca nos dois portais e lê os títulos da tela |
| `buscar.py` | chama o novo, usa os títulos reais do antigo (ou simula); classifica cada busca |
| `pagina.py` | página com placar, busca por busca, roteiro e proposta de evolução |
| `docs/as-is-eds.md` | como o antigo funcionava e onde falhava (Task #1384470) |
| `docs/como-funciona.md` | como o novo funciona, em linguagem simples (Task #1384471) |

## Contexto e decisões (para retomar ou escalar)

| Data | Decisão (Fabio) | Por quê |
|---|---|---|
| 30/11/2026 | Antigo × novo **lado a lado**, com as mesmas buscas | a Duda quer ver que o novo resolve o que o antigo não resolvia |
| 30/11/2026 | Entrega numa **página com placar** (tema claro, tokens do DS MS em `ds-tokens.css`) | a Duda abre uma página só, sem instalar nada |
| 30/11/2026 | **Projeto próprio** (não no `lancar-demandas-xvia` nem no `xvia-e2e` da X-VIA) | é do Fabio; o `xvia-e2e` é repositório da X-VIA e pediria alinhamento |
| 30/11/2026 | Buscas **reais** do Matomo, incluindo as que deram errado; serviço esperado revisado pelo Fabio | evitar placar com buscas escolhidas a dedo |
| 30/11/2026 | **Um vídeo por busca e por portal**, lado a lado na página, só para a Duda ver | mostrar a busca acontecendo, não só o número |
| 30/11/2026 | Gravação em **1440×900**, tela de notebook sem zoom; cada vídeo fica na linha da busca, com link para abrir em tela cheia | 960×600 deixava o portal apertado |
| 30/11/2026 | O placar do antigo vem da **tela real**; o serviço esperado aceita o nome de produção do mesmo serviço (ex.: o boleto da PGE) | a planilha tem títulos antigos; sem isso o antigo perdia ponto injustamente |
| 30/11/2026 | No antigo, o aviso de privacidade é **aceito** ("Prosseguir com todos"); no novo, **recusado** ("Rejeitar todos"). O aviso é resolvido antes de gravar, para o vídeo começar limpo | pedido do Fabio: o antigo só deixa mexer com o aviso aceito |

**Teste rápido de gravação (30/11/2026):** Playwright + Edge (o Chromium do Playwright não abre nesta máquina; mesmo
arranjo do `guia-carta-servico`). Os dois portais gravam: o reCAPTCHA do antigo deixou a busca passar, e o dev do novo
abriu sem VPN. 960×600 dá cerca de 1 MB por vídeo. A gravação real do antigo mostrou que a **simulação erra**: em
"ipva", o antigo real põe em 1º "Emitir boleto para pagar IPVA ou licenciamento de veículos em Dívida Ativa" (PGE),
porque os títulos em produção diferem da planilha. Por isso a proposta é o placar do antigo vir dos resultados reais
lidos na tela (simulação só como reserva).

Seletores que funcionaram:

| Portal | Endereço | Aviso | Caixa de busca | Resultado |
|---|---|---|---|---|
| Antigo | `https://www.ms.gov.br/` → `/buscar/q=<termo>` | `#onetrust-accept-btn-handler` | `input[placeholder^="Ex: CNH"]` | aba "Serviços (N)" (maiúsculo é só CSS) |
| Novo (dev) | `https://portal.dev.pgd.ms.gov.br/` → `/servicos?q=<termo>` | `#onetrust-reject-all-handler` (há outro "Rejeitar todos" escondido) | `input[placeholder^="Busque por"]` | "Mostrando N de M serviços" |

**Para escalar:** mais buscas = mais linhas no `casos.json` (o Matomo tem 300 termos no período). Rodar de novo
depois de cada mudança da X-VIA no buscador mostra se melhorou. O dev do novo mostra categorias de teste "[QA-MS]"
nos filtros; para mostrar a gente de fora, trocar para homologação ou produção.

## Limites conhecidos

- **O antigo vem da tela real** (10 primeiros títulos da página de resultado). Só a busca cuja gravação falhar cai na
  simulação: a regra do código do EDS (`service_search_filter.py`) sobre
  `D:\SETDIG\2026\Projetos\cruzamento-carta\planilha_cartas.csv`, que usa só a sigla do órgão e títulos que podem
  diferir dos de produção.
- O catálogo do novo (dev) e o da planilha podem não ser idênticos; não foi conferido (o gateway não devolve o total
  sem termo de busca).
- Buscas do Matomo: URLs `/buscar/q=` do site 298, de 01/06 a 29/11/2026. Termos com CPF, placa ou nome de pessoa
  foram deixados de fora.
