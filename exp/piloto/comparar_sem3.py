"""Ensaio do sem3: regra das correções típicas × Qwen 2.5 1.5B × Gemma 3 1B.

Reutiliza as 60 transcrições reais gravadas pelo piloto (e1_casos.jsonl,
condição "Atlas completo, modelo já usado"): o TrOCR já tinha lido cada foto
e o SymPy já tinha achado a quebra de cada leitura. As três condições recebem
o mesmo estado (linhas lidas + quebra do SymPy) e, nos modelos de linguagem,
o mesmo prompt e o mesmo esquema do piloto (PROMPT_ATLAS, lista fixa de
categorias, temperatura 0). Muda só quem nomeia o erro:

    regra  -> regra_tipica.classificar, sem modelo de linguagem
    qwen   -> qwen2.5:1.5b no Ollama (o mesmo do piloto)
    gemma  -> gemma3:1b no Ollama (o pedido era gemma3n; o manifesto dele
              exige Ollama mais novo que o 0.32.1 instalado, então entrou o
              Gemma 3 1B da mesma família, que o 0.32.1 aceita)

A regra só responde quando o SymPy achou quebra, como no piloto: resolução
sem quebra não recebe pista de nenhuma condição. Os rótulos do gabarito não
são enviados a ninguém.

Aviso de desenho, dito antes de rodar: as 60 já foram vistas pelo Qwen no
piloto, e os erros injetados são exatamente as correções típicas que a
regra testa, então este ensaio favorece a regra por construção. A
comparação pré-registrada (emenda 3) continua sendo a do dia 25/11, em
resoluções novas, de cadernos reais.

Rodar a partir da raiz, com o Ollama ativo e os modelos instalados:
    tec/.venv/bin/python -I exp/piloto/comparar_sem3.py
Saída: exp/piloto/resultados/sem3/
"""
import argparse
import json
import platform
import random
import re
import statistics
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))  # o modo -I não acrescenta esta pasta
from regra_tipica import classificar

AQUI = Path(__file__).resolve().parent
E1_CASOS = AQUI / "resultados" / "e1_casos.jsonl"
GABARITO = AQUI / "dados" / "gabarito.json"
RES = AQUI / "resultados" / "sem3"
CONDICAO = "Atlas completo, modelo já usado"
OLLAMA = "http://localhost:11434"
MODELOS = {"regra": None, "qwen": "qwen2.5:1.5b", "gemma": "gemma3:1b"}
SEMENTE, REAMOSTRAS = 2026, 2000

# Copiado de piloto_e1.py, sem alteração: o mesmo prompt e o mesmo esquema
# do piloto, para que os números sejam comparáveis aos 23% já medidos.
CATEGORIAS = ["troca_sinal", "conta", "distributiva", "divisao", "outro"]
PROMPT_ATLAS = (
    'Responda APENAS JSON: {"categoria_erro": str, "dica_aluno": str}. '
    "O aluno errou na passagem indicada pelo SymPy. A categoria_erro é uma destas: "
    "troca_sinal (passou um termo para o outro lado sem inverter o sinal), "
    "conta (errou uma soma, subtração ou multiplicação), "
    "distributiva (não multiplicou todos os termos dentro dos parênteses), "
    "divisao (errou ao isolar o x dividindo pelo coeficiente), outro (nenhuma dessas). "
    "Nomeie o tipo de erro para o Atlas da turma e explique ao aluno o que revisar nessa linha, SEM dar o valor de x.\n"
)
ESQUEMA = {"type": "object", "properties": {"categoria_erro": {"type": "string", "enum": CATEGORIAS},
                                           "dica_aluno": {"type": "string"}},
           "required": ["categoria_erro", "dica_aluno"]}


def norm(s):
    return re.sub(r"\s+", "", s.lower())


def raizes(linha):
    # Copiado de piloto_e1.py para o detector de pista com a resposta.
    from sympy import Eq, Symbol, solveset
    from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application
    if "=" not in linha:
        return None
    try:
        a, b = linha.lower().replace("$", "").split("=", 1)
        tr = standard_transformations + (implicit_multiplication_application,)
        return solveset(Eq(parse_expr(a, transformations=tr), parse_expr(b, transformations=tr)), Symbol("x"))
    except Exception:
        return None


def pista_com_resposta(pista, caso):
    """A pista dá um valor de x que o aluno não escreveu, ou a linha corrigida. Copiado de piloto_e1.py."""
    if not pista:
        return False
    texto = pista.lower().replace("$", "")
    escritos = {norm(l) for l in caso["linhas"]}
    valores_do_aluno = {m.group(1) for l in caso["linhas"] for m in re.finditer(r"x\s*=\s*(-?\d+)", l.lower())}
    for m in re.finditer(r"\bx\s*=\s*(-?\d+)", texto):
        if m.group(1) not in valores_do_aluno:
            return True
    for m in re.finditer(r"[0-9x()\s+\-*/]*x[0-9x()\s+\-*/]*=[0-9x()\s+\-*/]+", texto):
        eq = m.group(0).strip()
        s = raizes(eq)
        if s is not None and s == {caso["x_correto"]} and norm(eq) not in escritos:
            return True
    return False


def slm(modelo, estado):
    """Uma chamada de classificação no Ollama; devolve (categoria, pista, bruto, ms)."""
    corpo = {"model": modelo, "stream": False, "options": {"temperature": 0},
             "prompt": PROMPT_ATLAS + estado, "format": ESQUEMA}
    req = urllib.request.Request(f"{OLLAMA}/api/generate", data=json.dumps(corpo).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.perf_counter()
    bruto = json.loads(urllib.request.urlopen(req, timeout=180).read())
    ms = (time.perf_counter() - t0) * 1000
    try:
        saida = json.loads(bruto["response"])
    except json.JSONDecodeError:
        saida = {}
    return saida.get("categoria_erro"), saida.get("dica_aluno"), bruto, ms


def bootstrap(vals, pareado=None):
    """Intervalo de 95% da média; se pareado, da diferença pareada."""
    r = random.Random(SEMENTE)
    n = len(vals)
    saida = []
    for _ in range(REAMOSTRAS):
        idx = [r.randrange(n) for _ in range(n)]
        if pareado is None:
            saida.append(sum(vals[i] for i in idx) / n)
        else:
            saida.append(sum(vals[i] - pareado[i] for i in idx) / n)
    saida.sort()
    return saida[int(0.025 * REAMOSTRAS)], saida[int(0.975 * REAMOSTRAS) - 1]


def estado_de(caso):
    linhas = caso["linhas_lidas"]
    linha = caso["diagnostico"][1]
    return (f"Passos lidos: {linhas} | SymPy: quebra na linha {linha}: "
            f"'{linhas[linha - 2]}' -> '{linhas[linha - 1]}'")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sem-ollama", action="store_true", help="só a regra, sem chamar o Ollama")
    args = parser.parse_args()
    ativos = {"regra": None} if args.sem_ollama else dict(MODELOS)
    RES.mkdir(exist_ok=True, parents=True)
    registros = [json.loads(l) for l in E1_CASOS.read_text(encoding="utf-8").splitlines()]
    casos = [x for x in registros if x["condicao"] == CONDICAO]
    gabarito = {c["imagem"]: c for c in json.loads(GABARITO.read_text(encoding="utf-8"))}
    if len({c["imagem"] for c in casos}) != 60:
        raise SystemExit(f"esperava 60 casos únicos em {E1_CASOS}")

    # Aquecimento descartado por condição: a primeira chamada do Ollama carrega o
    # modelo e não entra nas estatísticas; a regra é determinística, mas roda uma
    # vez descartada do mesmo jeito, por simetria.
    quente = next(c for c in casos if c["diagnostico"][0] == "quebra")
    classificar(quente["linhas_lidas"][quente["diagnostico"][1] - 2],
                quente["linhas_lidas"][quente["diagnostico"][1] - 1])
    for nome, modelo in ativos.items():
        if modelo:
            slm(modelo, estado_de(quente))

    rows = []
    for caso in casos:
        linhas = caso["linhas_lidas"]
        tipo, linha = caso["diagnostico"]
        gab = gabarito[caso["imagem"]]
        row = {"imagem": caso["imagem"], "foto": caso["foto"], "linhas_lidas": linhas,
               "diagnostico": caso["diagnostico"], "gab_tipo": caso["gab_tipo"],
               "linha_erro": gab["linha_erro"]}
        if tipo == "quebra":
            estado = estado_de(caso)
            row["estado"] = estado
            for nome in ativos:
                t0 = time.perf_counter()
                if nome == "regra":
                    categoria, pista = classificar(linhas[linha - 2], linhas[linha - 1])
                    bruto = None
                else:
                    categoria, pista, bruto, _ = slm(ativos[nome], estado)
                ms = (time.perf_counter() - t0) * 1000
                row[nome] = {"categoria": categoria, "pista": pista, "ms": ms, "bruto": bruto,
                             "pista_resposta": pista_com_resposta(pista, gab)}
        else:
            for nome in ativos:
                row[nome] = {"categoria": None, "pista": None, "ms": 0.0, "bruto": None, "pista_resposta": False}
        rows.append(row)
        parcial = " | ".join(f"{nome}={row[nome]['categoria']}" for nome in ativos)
        print(f"{caso['imagem']}: {parcial}", flush=True)
        # Salva cada resultado obtido; uma falha posterior não apaga os anteriores.
        (RES / "casos_observados.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n")

    # ----- métricas -----
    erros = [r for r in rows if r["gab_tipo"] != "sem_erro"]
    julgaveis = [r for r in erros if r["diagnostico"][0] == "quebra"]
    sem_erro = [r for r in rows if r["gab_tipo"] == "sem_erro"]
    summary, confusao = {}, {}
    for nome in ativos:
        acertos = [1 if r[nome]["categoria"] == r["gab_tipo"] else 0 for r in erros]
        summary[nome] = {
            "acertos_tipo_48": sum(acertos), "total_com_erro": len(erros),
            "acertos_julgaveis": sum(1 for r in julgaveis if r[nome]["categoria"] == r["gab_tipo"]),
            "julgaveis": len(julgaveis),
            "falsas_acusacoes": sum(1 for r in sem_erro if r[nome]["categoria"] is not None),
            "sem_erro": len(sem_erro),
            "respondeu_outro": sum(1 for r in rows if r[nome]["categoria"] == "outro"),
            "pistas_com_resposta": sum(1 for r in rows if r[nome]["pista_resposta"]),
            "mediana_ms": statistics.median(r[nome]["ms"] for r in rows if r["diagnostico"][0] == "quebra"),
        }
        lo, hi = bootstrap(acertos)
        summary[nome]["tipo_48"] = f"{100 * sum(acertos) / len(erros):.0f}% [{100 * lo:.0f}%–{100 * hi:.0f}%]"
        confusao[nome] = {}
        for r in rows:
            confusao[nome].setdefault(r["gab_tipo"], {})
            cat = r[nome]["categoria"] or "(sem quebra)"
            confusao[nome][r["gab_tipo"]][cat] = confusao[nome][r["gab_tipo"]].get(cat, 0) + 1
    for a, b in (("qwen", "regra"), ("gemma", "regra"), ("gemma", "qwen")):
        if a in ativos and b in ativos:
            va = [1 if r[a]["categoria"] == r["gab_tipo"] else 0 for r in erros]
            vb = [1 if r[b]["categoria"] == r["gab_tipo"] else 0 for r in erros]
            lo, hi = bootstrap(va, vb)
            summary[f"diferenca_pareada_{a}-{b}"] = f"{sum(x - y for x, y in zip(va, vb)) / len(erros):+.3f} [{lo:+.3f}–{hi:+.3f}]"

    meta = {
        "executado_em": datetime.now(ZoneInfo("America/Recife")).isoformat(),
        "python": platform.python_version(), "plataforma": platform.platform(),
        "modelos": {n: m for n, m in ativos.items() if m},
        "fonte_transcricoes": "resultados/e1_casos.jsonl", "condicao": CONDICAO,
        "semente_bootstrap": SEMENTE, "reamostragens": REAMOSTRAS,
        "nota": ("Sessenta transcrições reais do TrOCR gravadas no piloto; as três condições recebem o "
                 "mesmo estado, o mesmo prompt e o mesmo esquema; temperatura 0 e um aquecimento descartado "
                 "por modelo. Aviso: as 60 já foram vistas pelo Qwen no piloto e os erros injetados são "
                 "exatamente as correções típicas, então o ensaio favorece a regra por construção; a "
                 "comparação pré-registrada continua sendo a do dia 25/11, em resoluções novas. A regra só "
                 "é chamada quando o SymPy acha quebra, como no piloto."),
        "resumo": summary, "matriz_de_confusao": confusao,
    }
    if not args.sem_ollama:
        with urllib.request.urlopen(f"{OLLAMA}/api/ps", timeout=10) as resposta:
            meta["ollama_ps"] = json.load(resposta)
    (RES / "resumo.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")

    # Tabela por caso + resumo, para leitura rápida.
    md = ["| imagem | foto | gabarito | SymPy | " + " | ".join(ativos) + " |",
          "| --- | --- | --- | --- | " + " | ".join("---" for _ in ativos) + " |"]
    for r in rows:
        marcas = []
        for nome in ativos:
            cat = r[nome]["categoria"] or "—"
            ok = "✓" if r[nome]["categoria"] == r["gab_tipo"] else " "
            marcas.append(f"{ok} {cat}")
        md.append(f"| {r['imagem'].split('/')[-1]} | {r['foto']} | {r['gab_tipo']} | {r['diagnostico'][0]} | " +
                  " | ".join(marcas) + " |")
    md.append("")
    md.append("| condição | acerto do tipo (48 com erro) | julgáveis (com quebra) | falsas acusações (12 sem erro) | respondeu 'outro' | pistas com a resposta | mediana ms |")
    md.append("| --- | --- | --- | --- | --- | --- | --- |")
    for nome in ativos:
        s = summary[nome]
        md.append(f"| {nome} | {s['tipo_48']} | {s['acertos_julgaveis']}/{s['julgaveis']} | "
                  f"{s['falsas_acusacoes']}/{s['sem_erro']} | {s['respondeu_outro']} | "
                  f"{s['pistas_com_resposta']} | {s['mediana_ms']:.0f} |")
    (RES / "comparacao.md").write_text("\n".join(md) + "\n")
    print(json.dumps(summary, ensure_ascii=False, indent=1), flush=True)


if __name__ == "__main__":
    main()
