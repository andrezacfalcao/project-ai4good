// Gera sem2/sem2.pptx: 5 slides do seminário de demonstração (sem2).
// Os números do slide 2 e a saída do slide 3 são lidos de sem2/execucoes.jsonl, gravado por sem2/demo.py:
// nenhum número é digitado aqui. As notas trazem só os fatos de apoio; a fala é da aluna.
// Rodar a partir da raiz, com o pptxgenjs instalado (npm install pptxgenjs@3.12.0):
//   node sem2/gerar_slides.js
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const AQUI = __dirname;
const RAIZ = path.resolve(AQUI, "..");
const IMG_DEMO = "tec/cadernos/caderno-1.png";
const IMG_FALHA = "exp/piloto/dados/imagens/sem_erro-06.png";

const execs = fs.readFileSync(path.join(AQUI, "execucoes.jsonl"), "utf8").trim().split("\n").map(JSON.parse);
const limpas = execs.filter((e) => !e.commit.includes("sem commit"));
const base = limpas.length ? limpas : execs;
const ultima = (img) => [...base].reverse().find((e) => e.imagem === img);
const demo = ultima(IMG_DEMO);
const falha = ultima(IMG_FALHA);
if (!demo || !falha) throw new Error("rode sem2/demo.py nas duas imagens antes de gerar os slides");
const mesmas = base.filter((e) => e.commit === demo.commit);
const fria = mesmas.reduce((a, e) => (e.t_foto_a_pista_s > a.t_foto_a_pista_s ? e : a), mesmas[0]);

const gb = (b) => (b / 2 ** 30).toFixed(2).replace(".", ",");
const s1 = (x) => x.toFixed(1).replace(".", ",");
const memTotal = (e) => e.pico_python_bytes + (e.qwen_rss_bytes || e.qwen_size_bytes || 0);
const maquinaCurta = demo.maquina.split(",").slice(0, 2).join(",");

const C = { tinta: "1D2B4A", caneta: "D7263D", verde: "2E8B57", azul: "2F6FB3", cinza: "5B6475", papel: "EEF2F8", branco: "FFFFFF", claro: "9AA5B8" };
const HEAD = "Cambria", BODY = "Calibri", MONO = "Menlo";

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 pol.
pres.author = "Andreza Maria Coutinho Falcão";
pres.title = "Atlas do Erro · seminário de demonstração (sem2)";
pres.theme = { headFontFace: HEAD, bodyFontFace: BODY };
pres.defineSlideMaster({
  title: "CONTEUDO", background: { color: C.branco },
  objects: [{ text: { text: "Andreza Falcão · Atlas do Erro · sem2", options: { x: 0.5, y: 5.2, w: 5, h: 0.3, fontSize: 10, color: C.cinza } } }],
  slideNumber: { x: 9.0, y: 5.2, w: 0.5, h: 0.3, fontSize: 10, color: C.cinza, align: "right" },
});
pres.defineSlideMaster({ title: "ESCURO", background: { color: C.tinta }, objects: [] });

const titulo = (s, t) => s.addText(t, { x: 0.5, y: 0.3, w: 9, h: 0.75, fontFace: HEAD, fontSize: 26, bold: true, color: C.tinta, margin: 0, valign: "middle" });
const legenda = (s, t, x, y, w, h = 0.3) => s.addText(t, { x, y, w, h, fontSize: 11, color: C.cinza, margin: 0, valign: "top" });
const caixa = (s, x, y, w, h, cor) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.1, fill: { color: cor || C.papel }, line: { type: "none" } });
const marca = (s, x, y, w, h) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.1, fill: { type: "none" }, line: { color: C.caneta, width: 2.5 } });
const numero = (s, x, y, w, grande, pequeno, cor) => {
  s.addText(grande, { x, y, w, h: 0.75, fontFace: HEAD, fontSize: 34, bold: true, color: cor || C.tinta, margin: 0 });
  s.addText(pequeno, { x, y: y + 0.75, w, h: 0.6, fontSize: 12, color: C.cinza, margin: 0, valign: "top" });
};
const linhasLidas = (e) => e.linhas.map((l, i) => `${i + 1}: ${l}`).join("\n");

// ---------- 1 · ponta a ponta, ao vivo ----------
let s = pres.addSlide({ masterName: "CONTEUDO" });
titulo(s, "Ao vivo: a foto do caderno vira a linha da quebra e uma pista");
s.addImage({ path: path.join(RAIZ, IMG_DEMO), x: 0.5, y: 1.3, w: 4.2, h: 2.52, altText: "A entrada: resolução de 2x + 4 = 10 em três linhas" });
legenda(s, "a entrada (imagem de teste do tec)", 0.5, 3.9, 4.2);
caixa(s, 5.1, 1.3, 4.4, 2.55);
s.addText([
  { text: "quem usa", options: { bold: true, color: C.azul, breakLine: true } },
  { text: "o professor fotografa no celular da turma; o aluno do 7º ano lê a pista e corrige no caderno", options: { breakLine: true } },
], { x: 5.3, y: 1.4, w: 4.0, h: 1.2, fontSize: 14, color: C.tinta, margin: 0, valign: "top" });
s.addText(`./tec/site/rodar_react.sh\ntec/.venv/bin/python sem2/demo.py\n  ${IMG_DEMO}`, { x: 5.3, y: 2.65, w: 4.0, h: 0.95, fontFace: MONO, fontSize: 10.5, color: C.tinta, margin: 0, valign: "top" });
s.addText("→ demo ao vivo", { x: 5.1, y: 4.05, w: 4.4, h: 0.5, fontSize: 18, bold: true, color: C.caneta, margin: 0, align: "right" });
s.addNotes([
  "FATOS DE APOIO (a fala é sua):",
  `- comando: HF_HUB_OFFLINE=1 tec/.venv/bin/python sem2/demo.py ${IMG_DEMO}`,
  "- caminho: recorte pelos vãos (passo 3) → TrOCR (passo 4) → SymPy (passo 6) → Qwen 1.5B, lista fixa (passo 7)",
  `- no ensaio, o TrOCR leu: ${demo.linhas.join(" | ")}`,
  `- SymPy: quebra na linha ${demo.linha_quebra}; Qwen: ${demo.categoria}`,
  `- pista no ensaio: "${demo.pista}"`,
  "- a imagem é sintética (fonte que imita letra à mão). Se der tempo, rode também uma foto sua, escrita à mão.",
].join("\n"));

// ---------- 2 · quanto custa ----------
s = pres.addSlide({ masterName: "CONTEUDO" });
titulo(s, "Quanto custa: medido agora × o que o flx dizia");
caixa(s, 0.5, 1.25, 4.3, 3.4);
s.addText("medido · esta execução", { x: 0.7, y: 1.35, w: 3.9, h: 0.35, fontSize: 13, bold: true, color: C.caneta, margin: 0 });
numero(s, 0.7, 1.8, 3.9, `${s1(demo.t_foto_a_pista_s)} s`, `da foto à pista, com o Qwen já carregado (1ª chamada: ${s1(fria.t_foto_a_pista_s)} s)`, C.caneta);
numero(s, 0.7, 3.1, 3.9, `${gb(memTotal(demo))} GB`, `pico de memória: ${gb(demo.pico_python_bytes)} Python (TrOCR + SymPy) + ${gb(demo.qwen_rss_bytes || demo.qwen_size_bytes)} Qwen`, C.caneta);
caixa(s, 5.2, 1.25, 4.3, 3.4);
s.addText("flx · § 2", { x: 5.4, y: 1.35, w: 3.9, h: 0.35, fontSize: 13, bold: true, color: C.azul, margin: 0 });
numero(s, 5.4, 1.8, 3.9, "1,36–1,66 s", "por caderno, no notebook Linux com RTX 4050 · celular: não medido");
numero(s, 5.4, 3.1, 3.9, "não estimada", "memória RAM; o flx só mediu o disco: 1,23 GB dos dois modelos");
marca(s, 0.45, 1.75, 4.4, 1.35);
legenda(s, `${maquinaCurta} · commit ${demo.commit} · ${demo.quando.replace("T", " ")} · critério do brw: até 10 s no celular · R$ 0 por mês, nada sai do aparelho`, 0.5, 4.75, 9.0, 0.4);
s.addNotes([
  "FATOS DE APOIO (a fala é sua):",
  `- máquina: ${demo.maquina}; commit ${demo.commit}`,
  `- da foto à pista (passos 3 a 7, sem a carga do OCR): ${demo.t_foto_a_pista_s} s; carga do TrOCR: ${demo.t_carga_ocr_s} s; comando inteiro: ${demo.t_comando_s} s`,
  `- primeira chamada do mesmo commit (Qwen carregando no Ollama): ${fria.t_foto_a_pista_s} s`,
  `- pico do processo Python: ${gb(demo.pico_python_bytes)} GB; Qwen no Ollama: ${gb(demo.qwen_size_bytes || 0)} GB pelo /api/ps, ${gb(demo.qwen_rss_bytes || 0)} GB de RSS do llama-server`,
  "- flx § 2: caminho inteiro 1,36–1,66 s por caderno no notebook Linux (i5-13450HX, RTX 4050), sem a carga do OCR; memória RAM não medida; disco 1.231.901.028 bytes",
  "- diferença: o Mac não tem placa NVIDIA; o TrOCR roda em CPU e o Qwen pelo Metal. A 1ª chamada inclui carregar o Qwen.",
  "- em sala, leia o número que a tela mostrar; se der diferente do ensaio, diga.",
].join("\n"));

// ---------- 3 · a falha ----------
s = pres.addSlide({ masterName: "CONTEUDO" });
titulo(s, "A falha: o aluno acertou, e o Atlas diz que ele errou");
s.addImage({ path: path.join(RAIZ, IMG_FALHA), x: 0.5, y: 1.3, w: 3.0, h: 1.8, altText: "Entrada: 2x + 5 = 21, 2x = 16, x = 8, em folha pautada" });
legenda(s, "a entrada: folha com pauta (imagem de teste do exp)", 0.5, 3.15, 3.0, 0.5);
caixa(s, 3.8, 1.3, 2.75, 3.3);
s.addText("como saiu", { x: 3.95, y: 1.4, w: 2.5, h: 0.35, fontSize: 13, bold: true, color: C.caneta, margin: 0 });
s.addText(linhasLidas(falha), { x: 3.95, y: 1.8, w: 2.5, h: 0.85, fontFace: MONO, fontSize: 12, color: C.tinta, margin: 0, valign: "top" });
s.addText(`quebra na linha ${falha.linha_quebra}\n${falha.categoria}`, { x: 3.95, y: 2.7, w: 2.5, h: 0.6, fontSize: 14, bold: true, color: C.caneta, margin: 0, valign: "top" });
s.addText(`“${falha.pista.length > 120 ? falha.pista.slice(0, 117) + "…" : falha.pista}”`, { x: 3.95, y: 3.35, w: 2.5, h: 1.2, fontSize: 10, italic: true, color: C.cinza, margin: 0, valign: "top" });
caixa(s, 6.75, 1.3, 2.75, 3.3);
s.addText("o certo", { x: 6.9, y: 1.4, w: 2.5, h: 0.35, fontSize: 13, bold: true, color: C.verde, margin: 0 });
s.addText("1: 2x + 5 = 21\n2: 2x = 16\n3: x = 8", { x: 6.9, y: 1.8, w: 2.5, h: 0.85, fontFace: MONO, fontSize: 12, color: C.tinta, margin: 0, valign: "top" });
s.addText("sem quebra\nnenhuma pista", { x: 6.9, y: 2.7, w: 2.5, h: 0.6, fontSize: 14, bold: true, color: C.verde, margin: 0, valign: "top" });
marca(s, 3.9, 1.74, 1.75, 0.26);
legenda(s, "o 5 virou S na leitura, perto da pauta", 3.95, 4.65, 5.5);
s.addNotes([
  "FATOS DE APOIO (a fala é sua):",
  `- comando: HF_HUB_OFFLINE=1 tec/.venv/bin/python sem2/demo.py ${IMG_FALHA}`,
  `- o TrOCR leu: ${falha.linhas.join(" | ")} (o 5 da linha 1 virou S)`,
  `- o SymPy vê '2X + S = 21' como outra equação e aponta quebra na linha ${falha.linha_quebra}; o Qwen classifica como ${falha.categoria}`,
  `- pista completa: "${falha.pista}"`,
  "- gabarito do gerador do exp: sem quebra, x = 8. O aluno acertou.",
  "- quem é afetado: o aluno que acertou recebe 'você errou'; e o atlas do professor conta uma troca de sinal que não existe.",
  "- no piloto do exp, com pauta, a leitura caiu de 90% para 64% das linhas (exp § 2.4). O passo 5 (o aluno confere a transcrição) é o que pegaria esse erro, e ainda não foi medido.",
  "- reserva: exp/piloto/dados/imagens/distributiva-01.png (erro de distributiva classificado como troca_sinal, e a pista resolve a conta).",
].join("\n"));

// ---------- 4 · o que mudou desde o sem1 ----------
s = pres.addSlide({ masterName: "CONTEUDO" });
titulo(s, "Desde o sem1");
const linha4 = (y, rotulo, cor, texto) => {
  caixa(s, 0.5, y, 9.0, 1.35);
  s.addText(rotulo, { x: 0.75, y: y + 0.15, w: 1.6, h: 1.05, fontSize: 18, bold: true, color: cor, margin: 0, valign: "middle" });
  s.addText(texto, { x: 2.4, y: y + 0.15, w: 6.9, h: 1.05, fontSize: 18, color: C.tinta, margin: 0, valign: "middle" });
};
linha4(1.3, "sem1", C.cinza, "se o Qwen empatasse com a regra simples, ele saía da arquitetura");
linha4(2.85, "agora", C.caneta, "mantive o Qwen até o teste com cadernos reais, contra as correções típicas");
legenda(s, "o porquê vai na fala: 60 imagens sintéticas não provam que a regra ganha em caderno real", 0.5, 4.4, 9.0);
s.addNotes([
  "FATOS DE APOIO (a fala e a escolha são suas):",
  "- no sem1 (slide 4): 72% de localização no piloto, abaixo de 80%; com pauta, 90% → 64% das linhas; o Qwen chamou todo erro de troca de sinal.",
  "- regra pré-registrada no exp (1a03642): se o Qwen empatar com a regra mais simples, ele sai. Empatou (23% × 23%, 0 discordâncias em 48).",
  "- desvio assumido no exp § 2.4 (4): o Qwen fica até o experimento real, competindo contra a regra das correções típicas em cadernos de alunos de verdade.",
  "- o porquê: trocar um modelo de linguagem por uma regra constante baseando-se em apenas 60 casos sintéticos é precipitado; cadernos reais têm variações de álgebra que o modelo pode capturar melhor.",
].join("\n"));

// ---------- 5 · fecho ----------
s = pres.addSlide({ masterName: "ESCURO" });
s.addText("A IA erra na pauta e acusa quem acertou. O sem3 mede quantos erros o aluno pega na conferência.", {
  x: 0.5, y: 1.0, w: 5.2, h: 2.6, fontFace: HEAD, fontSize: 26, bold: true, color: C.branco, margin: 0, valign: "middle",
});
s.addImage({ path: path.join(RAIZ, IMG_FALHA), x: 6.0, y: 1.3, w: 3.5, h: 2.1, altText: "A entrada da falha, em folha pautada" });
s.addText("Andreza Falcão · AI4Good · UFRPE", { x: 0.5, y: 4.7, w: 6, h: 0.3, fontSize: 11, color: C.claro, margin: 0 });
s.addNotes("FATOS DE APOIO: o sem3 (25/11) é o experimento; o guia sugere que a falha mostrada aqui seja a primeira candidata a virar medida lá.");

const saida = path.join(AQUI, "sem2.pptx");
pres.writeFile({ fileName: saida }).then(() => console.log("ok:", saida));
