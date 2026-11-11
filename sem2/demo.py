"""Demo do sem2: roda o Atlas do Erro numa imagem, do recorte à pista, e mede o custo.

Usa o mesmo núcleo do site (tec/site/atlas.py): recorte pelos vãos, TrOCR, SymPy e Qwen com a lista
fixa de categorias. No fim, imprime a linha de custo desta execução (tempo e pico de memória), com o
commit e a máquina, e grava a mesma linha em sem2/execucoes.jsonl.

Na raiz do repositório, com o Ollama ativo:
    HF_HUB_OFFLINE=1 tec/.venv/bin/python sem2/demo.py tec/cadernos/caderno-1.png
"""
import argparse
import json
import platform
import resource
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

T_INICIO = time.perf_counter()
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "tec" / "site"))
import atlas  # noqa: E402

GABARITO_EXP = RAIZ / "exp" / "piloto" / "dados" / "gabarito.json"


def sh(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def maquina():
    if platform.system() == "Darwin":
        chip = sh("sysctl", "-n", "machdep.cpu.brand_string")
        mem = int(sh("sysctl", "-n", "hw.memsize") or 0) / 2**30
        return f"{chip}, {mem:.0f} GB, macOS {platform.mac_ver()[0]}"
    return f"{platform.processor() or platform.machine()}, {platform.system()} {platform.release()}"


def memoria_qwen():
    """Memória do modelo carregado no Ollama (/api/ps) e RSS do processo runner do Ollama."""
    tamanho = None
    try:
        ps = json.loads(urllib.request.urlopen(f"{atlas.OLLAMA}/api/ps", timeout=3).read())
        tamanho = sum(m.get("size", 0) for m in ps.get("models", [])) or None
    except OSError:
        pass
    rss = 0
    for linha in sh("ps", "-axo", "rss=,command=").splitlines():
        partes = linha.strip().split(None, 1)
        if len(partes) == 2 and "ollama" in partes[1] and ("runner" in partes[1] or "llama-server" in partes[1]):
            rss += int(partes[0]) * 1024
    return tamanho, (rss or None)


def gabarito(caminho):
    nome = Path(caminho).name
    if GABARITO_EXP.exists():
        for g in json.loads(GABARITO_EXP.read_text()):
            if Path(g["imagem"]).name == nome:
                return g
    return None


def gb(n):
    return f"{n / 2**30:.2f} GB" if n else "não medido"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("imagem")
    ap.add_argument("--modelo", default="qwen2.5:1.5b")
    a = ap.parse_args()

    commit = sh("git", "-C", str(RAIZ), "rev-parse", "--short", "HEAD") or "?"
    sujo = " (com mudanças sem commit)" if sh("git", "-C", str(RAIZ), "status", "--porcelain", "--untracked-files=no",
                                              "--", "sem2/demo.py", "tec/site/atlas.py") else ""
    print(f"Atlas do Erro · sem2 · commit {commit}{sujo} · {maquina()}\n")

    t0 = time.perf_counter()
    ocr = atlas.carregar_ocr()
    t_carga = time.perf_counter() - t0

    img = atlas.abrir(a.imagem)
    r = atlas.rodar(ocr, img, a.modelo, recorte="vaos", lista_fixa=True)

    print(f"foto: {a.imagem}")
    print(f"[passo 3] {len(r['faixas'])} linhas recortadas pelos vãos")
    print("[passo 4] o TrOCR leu:")
    for i, l in enumerate(r["linhas"], 1):
        print(f"           {i}: {l}")
    print(f"[passo 6] SymPy: {r['diag_texto']}")
    if r["diagnostico"] == "quebra":
        print(f"[passo 7] Qwen: categoria = {r['categoria']}")
        print(f"           pista = {r['pista']}")
        if r["pista_da_valor"]:
            print("           AVISO: a pista escreve um valor de x que não está nas linhas lidas")
    elif r["diagnostico"] == "ilegivel":
        print("[passo 5] leitura ilegível: o aluno corrige a transcrição ou tira outra foto")
    else:
        print("[passo 6] sem quebra: a resolução está certa")

    g = gabarito(a.imagem)
    if g:
        certo = f"quebra na linha {g['linha_erro']}, tipo {g['tipo']}" if g.get("linha_erro") else "sem quebra"
        print(f"\ngabarito (gerador do exp): escrito {g['linhas']} · {certo} · x = {g['x_correto']}")

    t_comando = time.perf_counter() - T_INICIO
    pico_py = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    pico_py = pico_py if platform.system() == "Darwin" else pico_py * 1024
    qwen_size, qwen_rss = memoria_qwen()

    print("\n--- custo desta execução ---")
    print(f"da foto à pista (passos 3 a 7, sem a carga do OCR): {r['t_total']:.2f} s")
    print(f"carga do TrOCR: {t_carga:.2f} s · comando inteiro: {t_comando:.2f} s")
    print(f"pico de memória do Python (TrOCR + SymPy): {gb(pico_py)}")
    print(f"Qwen no Ollama: {gb(qwen_size)} pelo /api/ps · {gb(qwen_rss)} de RSS do runner")
    soma = pico_py + (qwen_rss or qwen_size or 0)
    print(f"soma aproximada: {gb(soma)}")

    registro = {"quando": datetime.now().isoformat(timespec="seconds"), "commit": commit + sujo,
                "maquina": maquina(), "imagem": a.imagem, "modelo": a.modelo, "linhas": r["linhas"],
                "diagnostico": r["diagnostico"], "linha_quebra": r["linha_quebra"], "categoria": r["categoria"],
                "pista": r["pista"], "t_foto_a_pista_s": round(r["t_total"], 3), "t_carga_ocr_s": round(t_carga, 3),
                "t_comando_s": round(t_comando, 3), "pico_python_bytes": pico_py,
                "qwen_size_bytes": qwen_size, "qwen_rss_bytes": qwen_rss}
    with open(RAIZ / "sem2" / "execucoes.jsonl", "a") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
