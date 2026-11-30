// Grava um vídeo de cada busca de casos.json nos dois portais e lê os 10 primeiros títulos da tela.
//   node gravar.mjs                 todas as buscas
//   node gravar.mjs ipva rg         só essas
// Saída na pasta da rodada (saida/AAAA-MM-DD/): videos/<busca>-antigo.webm e -novo.webm, e gravacoes.json
// (títulos lidos da tela). RODADA=AAAA-MM-DD regrava numa rodada que já existe.
// Usa o Playwright do guia-carta-servico e o Edge (o Chromium do Playwright não abre nesta máquina).
import { chromium } from "file:///C:/Users/framos/Documents/SETDIG/2026/Projetos/guia-carta-servico/node_modules/playwright/index.mjs";
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";

const EDGE = process.env.EDGE_PATH ?? "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe";
const TELA = { width: 1440, height: 900 };  // tela de notebook comum, sem zoom (mesmo padrão do guia-carta-servico)
const RODADA = `saida/${process.env.RODADA ?? new Date().toLocaleDateString("sv")}`;  // sv = AAAA-MM-DD
const VIDEOS = `${RODADA}/videos`;
const ARQ = `${RODADA}/gravacoes.json`;

// Aviso de privacidade: no antigo é aceito (sem isso a página não deixa mexer); no novo, recusado.
const PORTAIS = {
  antigo: { url: "https://www.ms.gov.br/", aviso: "#onetrust-accept-btn-handler", caixa: 'input[placeholder^="Ex: CNH"]',
            pronto: "text=/serviços \\(\\d+\\)/i", titulos: "a h2" },
  novo: { url: "https://portal.dev.pgd.ms.gov.br/", aviso: "#onetrust-reject-all-handler", caixa: 'input[placeholder^="Busque por"]',
          pronto: "text=/Mostrando .* serviços|Nenhum serviço encontrado/i", titulos: ".service-card__title" },
};

const casos = JSON.parse(readFileSync("casos.json", "utf8")).casos;

// n\u00famero da busca na frente: "consultar d\u00e9bitos" e "consultar debitos" dariam o mesmo nome sem acento
const arquivo = (termo) => String(casos.findIndex((c) => c.termo === termo) + 1).padStart(2, "0") + "-" +
  termo.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
const so = process.argv.slice(2);
const lista = so.length ? casos.filter((c) => so.includes(c.termo)) : casos;
const gravacoes = existsSync(ARQ) ? JSON.parse(readFileSync(ARQ, "utf8")) : {};
mkdirSync(VIDEOS, { recursive: true });

const browser = await chromium.launch({ executablePath: EDGE, headless: true });

async function estadoSemAviso(portal) {
  const ctx = await browser.newContext({ viewport: TELA });
  const p = await ctx.newPage();
  await p.goto(portal.url, { waitUntil: "domcontentloaded", timeout: 60000 });
  await p.locator(portal.aviso).click({ timeout: 20000 });
  await p.waitForTimeout(1000);
  const estado = await ctx.storageState();
  await ctx.close();
  return estado;
}

async function gravar(nome, portal, estado, termo) {
  const tmp = `${VIDEOS}/tmp`;
  const ctx = await browser.newContext({ viewport: TELA, storageState: estado, recordVideo: { dir: tmp, size: TELA } });
  const p = await ctx.newPage();
  const r = { titulos: [], erro: null };
  try {
    await p.goto(portal.url, { waitUntil: "domcontentloaded", timeout: 60000 });
    const caixa = p.locator(portal.caixa).first();
    await caixa.waitFor({ timeout: 30000 });
    await p.waitForTimeout(800);
    await caixa.click();
    await caixa.pressSequentially(termo, { delay: 140 });
    await p.waitForTimeout(400);
    await caixa.press("Enter");
    const pronto = p.locator(portal.pronto).first();
    await pronto.waitFor({ timeout: 40000 });
    await p.waitForTimeout(1500);
    await pronto.scrollIntoViewIfNeeded();
    await p.mouse.wheel(0, 200);
    await p.waitForTimeout(3000);
    r.titulos = (await p.locator(portal.titulos).allInnerTexts()).map((t) => t.trim()).filter(Boolean).slice(0, 10);
  } catch (e) {
    r.erro = e.message.split("\n")[0].slice(0, 200);
  }
  const video = p.video();
  await ctx.close();
  const destino = `${VIDEOS}/${arquivo(termo)}-${nome}.webm`;
  await video.saveAs(destino);
  await video.delete();
  rmSync(tmp, { recursive: true, force: true });
  r.video = destino.replace(`${RODADA}/`, "");  // relativo à pasta da rodada, onde fica a página
  return r;
}

for (const [nome, portal] of Object.entries(PORTAIS)) {
  const estado = await estadoSemAviso(portal);
  for (const c of lista) {
    const r = await gravar(nome, portal, estado, c.termo);
    (gravacoes[c.termo] ??= {})[nome] = { ...r, quando: new Date().toISOString() };
    writeFileSync(ARQ, JSON.stringify(gravacoes, null, 1));  // grava a cada busca: se cair no meio, não perde o feito
    console.log(`${nome.padEnd(6)} ${c.termo.padEnd(26)} ${r.erro ? "ERRO " + r.erro : r.titulos.length + " títulos"}`);
    await new Promise((ok) => setTimeout(ok, 2000));  // folga entre buscas (reCAPTCHA do antigo)
  }
}
await browser.close();
