"""Site do ensaio do sem3: o pipeline do Atlas com os três nomeadores lado a lado.

Um só caminho até a quebra — o TrOCR lê a foto, o SymPy acha a linha que quebra —
e três formas de nomear o erro: a regra das correções típicas (sem IA, ~15 ms),
o Qwen 2.5 1.5B e o Gemma 3 1B (os dois com o PROMPT_EXPLICITO da emenda 7).
Para as imagens do piloto, o gabarito aparece DEPOIS, para conferência — nunca é
enviado aos modelos. A leitura pode ser corrigida no passo 5 e re-conferida.

Não é o site do tec (aquele é o app.py antigo, entrega própria); este é o
instrumento de ensaio do sem3, ao lado de regra_tipica.py e comparar_sem3.py.

Rodar (na raiz, com o Ollama ativo e qwen2.5:1.5b e gemma3:1b instalados):
    ./exp/piloto/rodar_site_sem3.sh          # abre em http://localhost:8503
"""
import json
import sys
import time
from pathlib import Path

import streamlit as st
from PIL import Image

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(AQUI))

from comparar_sem3 import PROMPT_EXPLICITO, pista_com_resposta, slm  # noqa: E402
from piloto_e1 import diagnostico, separar_linhas  # noqa: E402
from regra_tipica import classificar  # noqa: E402

MODELOS = {"Qwen 2.5 1.5B": "qwen2.5:1.5b", "Gemma 3 1B": "gemma3:1b"}
CADERNOS = ["caderno-1.png", "caderno-2.png", "caderno-3.png"]

st.set_page_config(page_title="Atlas do Erro · sem3", layout="wide")
st.title("Atlas do Erro · ensaio sem3")
st.caption("a foto vira texto (TrOCR) → o texto vira quebra (SymPy) → a quebra vira nome de erro "
           "(regra × Qwen × Gemma) → o nome vira pista sem resposta")


@st.cache_resource
def carregar_trocr():
    from transformers import TrOCRProcessor, VisionEncoderDecoderModel
    processor = TrOCRProcessor.from_pretrained("microsoft/trocr-small-printed")
    model = VisionEncoderDecoderModel.from_pretrained("microsoft/trocr-small-printed")
    return processor, model


@st.cache_data
def gabarito():
    texto = (AQUI / "dados" / "gabarito.json").read_text(encoding="utf-8")
    return {c["imagem"]: c for c in json.loads(texto)}


def nomear(linhas, linha):
    """As três condições sobre o mesmo estado; devolve {nome: (categoria, pista, ms)}."""
    estado = (f"Passos lidos: {linhas} | SymPy: quebra na linha {linha}: "
              f"'{linhas[linha - 2]}' -> '{linhas[linha - 1]}'")
    t0 = time.perf_counter()
    categoria, pista = classificar(linhas[linha - 2], linhas[linha - 1])
    ms = (time.perf_counter() - t0) * 1000
    out = {"regra típica": (categoria, pista, ms)}
    for nome, modelo in MODELOS.items():
        try:
            categoria, pista, _, ms = slm(modelo, PROMPT_EXPLICITO, estado)
        except Exception as e:  # Ollama fora ou modelo não instalado
            categoria, pista = None, f"(falha ao chamar o Ollama: {e})"
        out[nome] = (categoria, pista, ms)
    return out


def mostrar_diagnostico_e_nomeadores(linhas, gab_case, rotulo="leitura do OCR"):
    st.subheader(f"2 · a quebra (SymPy, sobre a {rotulo})")
    tipo, linha = diagnostico(linhas)
    if tipo == "invalida":
        st.warning(f"leitura inválida na linha {linha} — nenhuma pista. como no piloto, as três "
                   "condições só são chamadas quando há quebra; aqui quem entra é o professor.")
        if gab_case and gab_case["linha_erro"] is not None:
            st.caption("o gabarito diz que há erro nesta resolução — a leitura escondeu.")
        return
    if tipo == "sem_quebra":
        st.success("equivalência mantida — sem quebra, nenhuma pista.")
        if gab_case and gab_case["linha_erro"] is not None:
            st.caption("o gabarito diz que há erro nesta resolução — a leitura escondeu.")
        return
    st.success(f"quebra na linha {linha}: '{linhas[linha - 2]}' → '{linhas[linha - 1]}'")

    st.subheader("3 · quem nomeia o erro: regra × Qwen × Gemma (mesma entrada)")
    with st.spinner("a regra refaz as correções típicas com o SymPy…"):
        resultado = nomear(linhas, linha)
    cols = st.columns(3)
    for col, (nome, (categoria, pista, ms)) in zip(cols, resultado.items()):
        tempo = f"{ms:.0f} ms" if ms < 1000 else f"{ms / 1000:.1f} s"
        col.metric(nome, categoria or "—", tempo)
        col.caption(pista or "(sem pista)")

    if gab_case:
        st.subheader("4 · o gabarito (conferência — nunca enviado aos modelos)")
        esperado = gab_case["tipo"]
        if esperado == "sem_erro":
            st.markdown(f"gabarito: **sem erro** — qualquer pista aqui é **falsa acusação**.")
            for nome, (categoria, pista, _) in resultado.items():
                marca = "✗ falsa acusação" if categoria else "✓ silêncio correto"
                st.markdown(f"- {nome}: {marca}")
        else:
            st.markdown(f"gabarito: **{esperado}**, quebra na linha {gab_case['linha_erro']}")
            for nome, (categoria, pista, _) in resultado.items():
                vazou = pista_com_resposta(pista, gab_case)
                marca = "✓" if categoria == esperado else "✗"
                extra = " · ⚠ a pista entregou a resposta" if vazou else ""
                st.markdown(f"- {nome}: {marca} respondeu `{categoria or '—'}`{extra}")


# ---------- fonte da imagem ----------
with st.sidebar:
    st.header("fonte da imagem")
    fonte = st.radio("escolha", ["resoluções do piloto (60)", "cadernos do tec (3)", "enviar foto"],
                     label_visibility="collapsed")
    st.divider()
    st.caption("os SLM usam o PROMPT_EXPLICITO da emenda 7; a regra é a `regra_tipica.py`; "
               "os dois SLM rodam no Ollama local. o gabarito, quando existe, só é usado "
               "DEPOIS, para conferir — nunca entra no prompt.")
    with st.expander("ver o prompt explícito"):
        st.code(PROMPT_EXPLICITO[:900] + "…")

imagem_pil, gab_case, nome = None, None, None
if fonte == "resoluções do piloto (60)":
    gab = gabarito()
    nome = st.selectbox("resolução", sorted(gab))
    caminho = AQUI / "dados" / nome
    imagem_pil = Image.open(caminho).convert("RGB")
    gab_case = gab[nome]
elif fonte == "cadernos do tec (3)":
    nome = st.selectbox("caderno", CADERNOS)
    imagem_pil = Image.open(RAIZ / "tec" / "cadernos" / nome).convert("RGB")
else:
    enviado = st.file_uploader("foto da resolução (uma conta por linha, de preferência)")
    if enviado is not None:
        nome = enviado.name
        imagem_pil = Image.open(enviado).convert("RGB")

if imagem_pil is not None:
    st.subheader("1 · a foto e a leitura (TrOCR)")
    # o OCR fica em cache por imagem: a reconferência do passo 5 não relê a foto
    chave = f"ocr::{nome}"
    if chave not in st.session_state:
        with st.spinner("carregando o TrOCR (a primeira vez demora ~10 s)…"):
            processor, model = carregar_trocr()
        with st.spinner("recortando pelas linhas de tinta e lendo…"):
            t0 = time.perf_counter()
            faixas = separar_linhas(imagem_pil)
            ids = model.generate(processor(images=faixas, return_tensors="pt").pixel_values)
            linhas = processor.batch_decode(ids, skip_special_tokens=True)
            t_ocr = time.perf_counter() - t0
        st.session_state[chave] = (faixas, linhas, t_ocr)
    faixas, linhas, t_ocr = st.session_state[chave]
    if not faixas:
        st.warning("nenhuma linha de tinta encontrada — o recorte não achou faixas nesta foto.")
    else:
        cols = st.columns(len(faixas))
        for col, faixa, l in zip(cols, faixas, linhas):
            col.image(faixa)
            col.caption(l or "(nada lido)")
        st.caption(f"{len(linhas)} linhas lidas em {t_ocr:.1f} s (TrOCR em CPU)")

        mostrar_diagnostico_e_nomeadores(linhas, gab_case)

        with st.expander("passo 5 · conferir a leitura e reconferir o diagnóstico"):
            editadas = [st.text_input(f"linha {i + 1}", value=l) for i, l in enumerate(linhas)]
            if st.button("reconferir com a leitura corrigida"):
                mostrar_diagnostico_e_nomeadores(editadas, gab_case, rotulo="leitura corrigida")
