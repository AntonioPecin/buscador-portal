"""Gera saida/<rodada>/buscador.html (placar antigo × novo, vídeos, roteiro e proposta) da rodada mais recente.

Uso: python pagina.py
"""
import html
import json
from collections import Counter
from pathlib import Path
from urllib.parse import quote

AQUI = Path(__file__).parent
ACERTO = {"1º lugar", "top 3", "certo"}
COR = {"1º lugar": "ok", "top 3": "ok", "certo": "ok", "até o 10º": "meio",
       "não achou": "ruim", "falso positivo": "ruim", "erro": "ruim"}
ROTEIRO = ["ipva", "rg", "pagar licenciamento", "bolitim de ocorrencia", "carteira de indentidade",
           "matrícula escolar", "certidão negativa", "comunicação de venda", "infracao", "carnaval"]

PROPOSTAS = [
    ("Pôr o nome popular da carta na busca, com o mesmo peso do nome",
     "A carta da carteira de identidade já diz \"fazer RG\" no nome popular, mas o buscador novo não lê esse campo.",
     "rg, 2 via do rg", "X-VIA codifica (1 linha no índice). Nenhum cadastro novo."),
    ("Desempatar pelos acessos da carta",
     "Quando vários serviços têm a palavra no nome (os 27 de IPVA), o mais acessado no Matomo vem primeiro.",
     "ipva", "SGD manda os acessos por carta (Matomo); X-VIA soma ao score."),
    ("Curar as palavras-chave a partir das buscas do Matomo, todo mês",
     "Pegar as buscas mais feitas e as que não levaram a clique e pôr o termo do cidadão na palavra-chave da carta certa.",
     "rg, indetidade, matrícula escolar", "SGD e órgão curam no CMS. Sem código."),
    ("Sinônimos e siglas",
     "Uma lista curta e mantida pela SGD: RG = carteira de identidade = CIN; CNH = habilitação; IE = inscrição estadual.",
     "rg, 2 via do rg, indetidade", "SGD mantém a lista; X-VIA liga no dicionário de busca."),
    ("Apertar a tolerância a erro em palavra curta",
     "Hoje \"carnaval\" traz \"cavalete\" e \"aline\" traz \"multa\". Exigir semelhança maior quando nenhuma palavra casa de verdade.",
     "carnaval, aline, sao paulo", "X-VIA ajusta os limites (wthresh) e o teste deste projeto confere."),
    ("Mostrar categoria e órgão como filtro na página de resultado",
     "O gateway já aceita categoria e órgão. Com o filtro na tela, quem busca \"nota fiscal\" (22 serviços) chega mais rápido.",
     "nota fiscal, inscrição estadual", "X-VIA (tela do portal). Dado já existe na carta."),
]


def e(t):
    return html.escape(str(t))


def placar(casos, lado):
    c = Counter(x[lado]["resultado"] for x in casos)
    return sum(c[k] for k in ACERTO), c


def selo(res):
    return f'<span class="selo {COR.get(res, "meio")}">{e(res)}</span>'


def lista(nomes, esperado):
    from buscar import normalizar
    alvos = [normalizar(x) for x in esperado]
    itens = []
    for i, n in enumerate(nomes[:3], 1):
        marca = " class=\"alvo\"" if any(a in normalizar(n) for a in alvos) else ""
        itens.append(f"<li{marca}>{e(n)}</li>")
    return f"<ol>{''.join(itens)}</ol>" if itens else '<span class="vazio">nada</span>'


PESQUISA = {"antigo": "https://www.ms.gov.br/buscar/q={}", "novo": "https://portal.dev.pgd.ms.gov.br/servicos?q={}"}


def pesquisar(termo, portal):
    """Botão que abre a busca já feita no portal, para refazer com um clique."""
    url = PESQUISA[portal].format(quote(termo, safe=""))
    return f'<a class="pesquisar" href="{e(url)}" target="_blank" rel="noopener">pesquisar no {portal} ↗</a>'


def video(lado):
    if not lado.get("video"):
        return ""
    v = e(lado["video"])
    return (f'<video src="{v}" controls preload="metadata" muted playsinline></video>'
            f'<a class="abrir" href="{v}" target="_blank">abrir vídeo em tela cheia</a>')


def gerar(dados):
    casos = dados["casos"]
    n = len(casos)
    ac_a, cont_a = placar(casos, "antigo")
    ac_n, cont_n = placar(casos, "novo")
    grupos = list(dict.fromkeys(c["grupo"] for c in casos))
    por_grupo = "".join(
        f"<tr><td>{e(g)}</td><td>{sum(c['antigo']['resultado'] in ACERTO for c in casos if c['grupo']==g)}</td>"
        f"<td>{sum(c['novo']['resultado'] in ACERTO for c in casos if c['grupo']==g)}</td>"
        f"<td>{sum(1 for c in casos if c['grupo']==g)}</td></tr>" for g in grupos)
    falhas_novo = [f'"{c["termo"]}" ({c["visitas"]} visitas)' for c in
                   sorted(casos, key=lambda c: -c["visitas"]) if c["novo"]["resultado"] not in ACERTO]
    erros = [c["termo"] for c in casos if c["novo"]["erro"]]
    sim = [c["termo"] for c in casos if c["antigo"].get("modo") == "simulado"]
    origem_antigo = ("O antigo é o <b>portal real</b> (www.ms.gov.br): o resultado foi lido da tela durante a gravação."
                     + (f" Nestas buscas a gravação falhou e o antigo foi simulado pela regra do código do EDS: "
                        f"{e(', '.join(sim))}." if sim else ""))
    aviso = (f'<p class="aviso">O buscador novo deu erro em: {e(", ".join(erros))}.</p>' if erros else "")

    linhas = "".join(
        f"<tr><td><b>{e(c['termo'])}</b><br><small>{e(c['grupo'])} · {c['visitas']} visitas</small></td>"
        f"<td><small>{e(' ou '.join(c['esperado']) or 'nada')}</small></td>"
        f"<td>{selo(c['antigo']['resultado'])} {pesquisar(c['termo'], 'antigo')}{lista(c['antigo']['nomes'], c['esperado'])}{video(c['antigo'])}</td>"
        f"<td>{selo(c['novo']['resultado'])}<small> {c['novo']['total']} result.</small> {pesquisar(c['termo'], 'novo')}"
        f"{lista(c['novo']['nomes'], c['esperado'])}{video(c['novo'])}</td></tr>"
        for c in casos)

    por_termo = {c["termo"]: c for c in casos}
    roteiro = "".join(
        f'<li><label><input type="checkbox" data-k="{e(t)}"> <b>{e(t)}</b> — deve aparecer: '
        f'{e(" ou ".join(por_termo[t]["esperado"]) or "nenhum serviço")}</label> {pesquisar(t, "novo")}</li>'
        for t in ROTEIRO if t in por_termo)

    propostas = "".join(
        f"<article><h3>{e(t)}</h3><p>{e(o)}</p><p><small><b>Buscas do teste que resolve:</b> {e(b)}<br>"
        f"<b>Quem faz:</b> {e(q)}</small></p></article>" for t, o, b, q in PROPOSTAS)

    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Buscador do portal</title>
<style>/*__TOKENS__*/</style>
<style>
/* tema claro fixo, só tokens do Design System MS (ds-tokens.css) */
:root{{color-scheme:light;--azul:var(--ds-color-brand-skyline);--verde:var(--ds-color-brand-forest-0);
--fundo:var(--ds-color-surface-tint);--card:var(--ds-color-surface);--texto:var(--ds-color-text-default);
--suave:var(--ds-color-text-muted);--linha:var(--ds-color-border)}}
*{{box-sizing:border-box}}body{{margin:0;font-family:var(--ds-font-family-sans);font-size:16px;line-height:1.5;background:var(--fundo);color:var(--texto)}}
h1,h2,h3{{font-family:var(--ds-font-family-heading)}}
main{{max-width:1100px;margin:0 auto;padding:16px}}h1{{color:var(--azul);margin:.2em 0;font-size:1.6em}}
header.faixa{{height:6px;background:linear-gradient(90deg,var(--ds-color-brand-skyline) 0 40%,var(--ds-color-brand-forest) 40% 70%,var(--ds-color-brand-golden) 70% 85%,var(--ds-color-brand-leaf) 85%)}}
.sub{{color:var(--suave);margin:0 0 16px}}a{{color:var(--azul)}}nav{{display:flex;flex-wrap:wrap;gap:6px;margin:16px 0}}
nav button{{border:1px solid var(--linha);background:var(--card);color:var(--texto);padding:8px 14px;border-radius:20px;cursor:pointer;font:inherit}}
nav button[aria-selected=true]{{background:var(--azul);color:#fff;border-color:var(--azul)}}
section{{display:none}}section.ativa{{display:block}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}}
.kpi{{background:var(--card);border:1px solid var(--linha);border-radius:12px;padding:16px}}
.kpi b{{display:block;font-size:2.6em;line-height:1.1}}.kpi.novo b{{color:var(--verde)}}
.frase{{font-size:1.15em;background:var(--card);border-left:4px solid var(--azul);padding:12px 16px;border-radius:8px}}
.rolar{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;background:var(--card)}}
th,td{{border-bottom:1px solid var(--linha);padding:8px;text-align:left;vertical-align:top}}
th{{background:var(--azul);color:#fff}}ol{{margin:4px 0 0;padding-left:18px;font-size:.88em}}li.alvo{{font-weight:700;color:var(--verde)}}
.selo{{display:inline-block;padding:1px 8px;border-radius:var(--ds-radius-huge);font-size:.82em;font-weight:600}}
.ok{{background:var(--ds-color-status-success-bg);color:var(--ds-color-status-success-fg)}}
.meio{{background:var(--ds-color-status-warning-bg);color:var(--ds-color-status-warning-fg)}}
.ruim{{background:var(--ds-color-status-danger-bg);color:var(--ds-color-status-danger-fg)}}
.vazio{{color:var(--suave);font-size:.88em}}small{{color:var(--suave)}}
.aviso{{background:var(--ds-color-status-warning-bg);color:var(--ds-color-status-warning-fg);padding:10px;border-radius:var(--ds-radius-sm)}}
article{{background:var(--card);border:1px solid var(--linha);border-radius:12px;padding:12px 16px;margin-bottom:10px}}
article h3{{margin:.2em 0;color:var(--azul);font-size:1.05em}}
td video{{display:block;width:100%;max-width:420px;margin-top:8px;border:1px solid var(--linha);border-radius:var(--ds-radius-sm);background:var(--ds-color-neutral-100)}}
a.abrir{{display:inline-block;margin-top:4px;font-size:.85em}}
a.pesquisar{{display:inline-block;margin:2px 0;padding:2px 10px;border:1px solid var(--ds-color-border-accent);
border-radius:var(--ds-radius-huge);background:var(--ds-color-primary-50);color:var(--azul);font-size:.8em;
font-weight:600;text-decoration:none;white-space:nowrap}}
a.pesquisar:hover,a.pesquisar:focus-visible{{background:var(--azul);color:var(--ds-color-neutral-0);outline:none}}
#roteiro li{{margin:8px 0}}#roteiro input{{transform:scale(1.3);margin-right:6px}}
</style></head><body><header class="faixa"></header><main>
<h1>Buscador do portal: antigo × novo</h1>
<p class="sub">Teste de {e(dados["data"])} com {n} buscas reais do portal antigo (Matomo, jun a nov/2026).
PBI <a href="https://tfs.sgi.ms.gov.br/tfs/Global/XVIA/_workitems/edit/1384469" target="_blank">#1384469</a>.</p>
{aviso}
<nav role="tablist">
<button role="tab" data-aba="placar" aria-selected="true">Placar</button>
<button role="tab" data-aba="buscas">Busca por busca</button>
<button role="tab" data-aba="como">Como funciona</button>
<button role="tab" data-aba="roteiro">Roteiro para testar</button>
<button role="tab" data-aba="evolucao">Evolução sem IA</button>
</nav>

<section id="placar" class="ativa">
<p class="frase">O buscador novo acerta <b>{ac_n} de {n}</b> buscas; o antigo acertava <b>{ac_a}</b>.
Ainda falha em: {e(", ".join(falhas_novo) or "nenhuma")}.</p>
<div class="kpis">
<div class="kpi"><small>Antigo (www.ms.gov.br)</small><b>{ac_a}/{n}</b>acertos no top 3</div>
<div class="kpi novo"><small>Novo (portal X-VIA, dev)</small><b>{ac_n}/{n}</b>acertos no top 3</div>
<div class="kpi"><small>Novo traz o que não devia</small><b>{cont_n["falso positivo"]}</b>de 4 buscas sem sentido</div>
</div>
<h2>Por tipo de busca</h2>
<div class="rolar"><table><tr><th>Tipo</th><th>Antigo</th><th>Novo</th><th>Buscas</th></tr>{por_grupo}</table></div>
<p><small>Acerto = o serviço certo aparece entre os 3 primeiros ou, nas buscas sem sentido, nada aparece.
{origem_antigo} O novo foi chamado no ambiente de desenvolvimento (portal.dev.pgd.ms.gov.br).
Cada busca tem o vídeo dos dois portais na aba "Busca por busca".</small></p>
</section>

<section id="buscas"><div class="rolar"><table>
<tr><th>Busca</th><th>Serviço esperado</th><th>Antigo (3 primeiros)</th><th>Novo (3 primeiros)</th></tr>{linhas}
</table></div><p><small>Em verde, o serviço esperado. "não achou" = fora dos 10 primeiros.</small></p></section>

<section id="como">
<h2>Antigo</h2><p>Procura o termo como foi digitado, como um bloco, no título, no nome popular, na palavra-chave e no órgão.
Mostra em ordem alfabética. Não aceita erro de digitação e não sabe o que é mais importante.</p>
<h2>Novo</h2><p>Tira acento, descarta palavras vazias ("de", "para"), procura palavra por palavra, aceita erro de digitação
e dá nota: acertar no nome ou na palavra-chave da carta vale mais que acertar na descrição. Mostra da maior nota para a menor.</p>
<p>Detalhes: <code>docs/as-is-eds.md</code> e <code>docs/como-funciona.md</code>.</p>
</section>

<section id="roteiro">
<p>Abra o portal novo, digite cada busca e marque se o serviço esperado aparece entre os 3 primeiros.
As marcações ficam só neste navegador.</p>
<ol id="roteiro">{roteiro}</ol><p id="conta"></p>
</section>

<section id="evolucao">
<p class="frase">Dá para melhorar sem IA, só com o que a carta e o Matomo já têm.
O teste deste projeto mede cada mudança: roda de novo e o placar mostra se melhorou.</p>
{propostas}
</section>
</main>
<script>
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{{
 document.querySelectorAll('nav button').forEach(x=>x.setAttribute('aria-selected',x===b));
 document.querySelectorAll('section').forEach(s=>s.classList.toggle('ativa',s.id===b.dataset.aba));}});
const caixas=[...document.querySelectorAll('#roteiro input')];
function conta(){{document.getElementById('conta').textContent=caixas.filter(c=>c.checked).length+' de '+caixas.length+' ok';}}
caixas.forEach(c=>{{try{{c.checked=localStorage.getItem('busca:'+c.dataset.k)==='1'}}catch(_){{}}
 c.onchange=()=>{{try{{localStorage.setItem('busca:'+c.dataset.k,c.checked?'1':'0')}}catch(_){{}};conta();}};}});conta();
</script></body></html>"""


def main():
    ultimo = sorted((AQUI / "saida").glob("*/resultados.json"))[-1]  # rodada mais recente
    dados = json.loads(ultimo.read_text(encoding="utf-8"))
    destino = ultimo.with_name("buscador.html")
    tokens = (AQUI / "ds-tokens.css").read_text(encoding="utf-8")
    destino.write_text(gerar(dados).replace("/*__TOKENS__*/", tokens), encoding="utf-8")
    # raiz do GitHub Pages abre a rodada mais recente
    rel = destino.relative_to(AQUI).as_posix()
    (AQUI / "index.html").write_text(
        f'<!doctype html><meta charset="utf-8"><title>Buscador do portal</title>'
        f'<meta http-equiv="refresh" content="0; url={rel}"><a href="{rel}">Abrir a rodada mais recente</a>\n',
        encoding="utf-8")
    print("gravado:", destino)


if __name__ == "__main__":
    main()
