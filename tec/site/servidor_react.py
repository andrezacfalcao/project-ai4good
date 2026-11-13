"""Servidor HTTP + API JSON para a interface React do Atlas do Erro (tec/site/react).

Usa o mesmo núcleo de tec/site/atlas.py (TrOCR + SymPy + Qwen via Ollama) e mede em tempo real
o tempo de execução e o pico de memória RAM (Python + Ollama runner) para o seminário sem2.

Como rodar na raiz do repositório:
    HF_HUB_OFFLINE=1 tec/.venv/bin/python tec/site/servidor_react.py --porta 8502
"""
import argparse
import base64
import io
import json
import platform
import resource
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
REACT_DIR = AQUI / "react"
sys.path.insert(0, str(AQUI))
import atlas  # noqa: E402

GAB_TEC = {
    "caderno-1.png": (["2x + 4 = 10", "2x = 10 + 4", "x = 7"], 2, "troca_sinal"),
    "caderno-2.png": (["3x - 6 = 9", "3x = 9 - 6", "x = 1"], 2, "troca_sinal"),
    "caderno-3.png": (["4x + 8 = 20", "4x = 20 + 8", "x = 7"], 2, "troca_sinal"),
}

OCR_CACHE = None
T_CARGA_OCR = 0.0
ATLAS_TURMA = [
    {"categoria": "troca_sinal", "exercicio": "Eq. 1º grau #1", "semana": "Semana 45"},
    {"categoria": "troca_sinal", "exercicio": "Eq. 1º grau #1", "semana": "Semana 45"},
    {"categoria": "distributiva", "exercicio": "Eq. 1º grau #2", "semana": "Semana 45"},
    {"categoria": "conta", "exercicio": "Eq. 1º grau #1", "semana": "Semana 45"},
]


def sh(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=8).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def info_maquina():
    if platform.system() == "Darwin":
        chip = sh("sysctl", "-n", "machdep.cpu.brand_string") or "Apple Silicon"
        mem = int(sh("sysctl", "-n", "hw.memsize") or 0) / 2**30
        return f"{chip}, {mem:.0f} GB, macOS {platform.mac_ver()[0]}"
    return f"{platform.processor() or platform.machine()}, {platform.system()} {platform.release()}"


def commit_atual():
    return sh("git", "-C", str(RAIZ), "rev-parse", "--short", "HEAD") or "?"


def memoria_sistema():
    pico_py = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if platform.system() != "Darwin":
        pico_py *= 1024
    qwen_size = None
    try:
        ps = json.loads(urllib.request.urlopen(f"{atlas.OLLAMA}/api/ps", timeout=2).read())
        qwen_size = sum(m.get("size", 0) for m in ps.get("models", [])) or None
    except OSError:
        pass
    qwen_rss = 0
    for linha in sh("ps", "-axo", "rss=,command=").splitlines():
        partes = linha.strip().split(None, 1)
        if len(partes) == 2 and "ollama" in partes[1] and ("runner" in partes[1] or "llama-server" in partes[1]):
            qwen_rss += int(partes[0]) * 1024
    qwen_rss = qwen_rss or None
    soma = pico_py + (qwen_rss or qwen_size or 0)
    return {
        "pico_python_bytes": pico_py,
        "pico_python_gb": round(pico_py / 2**30, 2),
        "qwen_size_bytes": qwen_size,
        "qwen_size_gb": round(qwen_size / 2**30, 2) if qwen_size else None,
        "qwen_rss_bytes": qwen_rss,
        "qwen_rss_gb": round(qwen_rss / 2**30, 2) if qwen_rss else None,
        "soma_gb": round(soma / 2**30, 2),
    }


def obter_ocr():
    global OCR_CACHE, T_CARGA_OCR
    if OCR_CACHE is None:
        t0 = time.perf_counter()
        OCR_CACHE = atlas.carregar_ocr()
        T_CARGA_OCR = round(time.perf_counter() - t0, 2)
    return OCR_CACHE


def listar_casos(conjunto):
    if conjunto == "tec":
        return [
            {
                "nome": n,
                "conjunto": "tec",
                "caminho": str(RAIZ / "tec" / "cadernos" / n),
                "linhas": l,
                "linha_erro": k,
                "tipo": t,
                "foto": "pauta" if n == "caderno-3.png" else "limpa",
            }
            for n, (l, k, t) in GAB_TEC.items()
        ]
    gab = RAIZ / "exp" / "piloto" / "dados" / "gabarito.json"
    if conjunto == "exp" and gab.exists():
        return [
            {
                "nome": Path(c["imagem"]).name,
                "conjunto": "exp",
                "caminho": str(gab.parent / c["imagem"]),
                "linhas": c["linhas"],
                "linha_erro": c["linha_erro"],
                "tipo": c["tipo"],
                "foto": c["foto"],
            }
            for c in json.loads(gab.read_text(encoding="utf-8"))
        ]
    return []


def norm(s):
    return "".join(s.lower().split())


def comparar(res, caso):
    if not caso:
        return None
    if caso["linha_erro"] is None:
        loc_ok = res["diagnostico"] == "sem_quebra"
    else:
        loc_ok = res["diagnostico"] == "quebra" and res["linha_quebra"] == caso["linha_erro"]
    exatas = sum(
        1 for i, l in enumerate(caso["linhas"]) if i < len(res["linhas"]) and norm(res["linhas"][i]) == norm(l)
    )
    tipo_ok = None if caso["linha_erro"] is None or caso["tipo"] == "sem_erro" else res["categoria"] == caso["tipo"]
    return {
        "loc_ok": loc_ok,
        "tipo_ok": tipo_ok,
        "exatas": exatas,
        "total": len(caso["linhas"]),
        "esperado_quebra": "sem quebra" if caso["linha_erro"] is None else f"linha {caso['linha_erro']}",
        "esperado_tipo": caso["tipo"],
        "linhas_esperadas": caso["linhas"],
    }


def img_para_b64(pil_img):
    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _json(self, dados, status=200):
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(corpo)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ("/", "/index.html", "/react.min.js", "/react-dom.min.js"):
            nome_arq = "index.html" if u.path == "/" else u.path.lstrip("/")
            arq = REACT_DIR / nome_arq
            corpo = arq.read_bytes()
            tipo = "application/javascript; charset=utf-8" if nome_arq.endswith(".js") else "text/html; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)
            return

        if u.path == "/api/status":
            modelos = atlas.modelos_instalados()
            self._json({
                "commit": commit_atual(),
                "maquina": info_maquina(),
                "modelos": modelos,
                "modelo_padrao": "qwen2.5:1.5b" if "qwen2.5:1.5b" in modelos else (modelos[0] if modelos else None),
                "t_carga_ocr_s": T_CARGA_OCR,
                "memoria": memoria_sistema(),
                "casos_tec": listar_casos("tec"),
                "casos_exp": listar_casos("exp"),
                "atlas_turma": ATLAS_TURMA,
            })
            return

        if u.path == "/api/imagem":
            qs = parse_qs(u.query)
            conj = qs.get("conjunto", ["tec"])[0]
            nome = qs.get("nome", ["caderno-1.png"])[0]
            caso = next((c for c in listar_casos(conj) if c["nome"] == nome), None)
            if not caso or not Path(caso["caminho"]).exists():
                self.send_error(404, "Imagem nao encontrada")
                return
            corpo = Path(caso["caminho"]).read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)
            return

        self.send_error(404, "Rota nao encontrada")

    def do_POST(self):
        u = urlparse(self.path)
        tam = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(tam).decode("utf-8")) if tam > 0 else {}

        if u.path == "/api/rodar":
            conj = payload.get("conjunto", "tec")
            nome = payload.get("nome", "caderno-1.png")
            modelo = payload.get("modelo", "qwen2.5:1.5b")
            recorte = payload.get("recorte", "vaos")
            lista_fixa = bool(payload.get("lista_fixa", True))
            linhas_editadas = payload.get("linhas")
            img_b64 = payload.get("imagem_b64")

            caso = None
            img = None
            if img_b64:
                cab, b64 = img_b64.split(",", 1) if "," in img_b64 else ("", img_b64)
                img = atlas.abrir(io.BytesIO(base64.b64decode(b64)))
            else:
                caso = next((c for c in listar_casos(conj) if c["nome"] == nome), None)
                if caso:
                    img = atlas.abrir(caso["caminho"])

            if img is None and not linhas_editadas:
                self._json({"erro": "Imagem não encontrada"}, status=400)
                return

            ocr_inst = obter_ocr() if linhas_editadas is None else None
            res = atlas.rodar(ocr_inst, img, modelo, recorte=recorte, lista_fixa=lista_fixa, linhas=linhas_editadas)

            # Se rodou com linhas editadas mas temos a imagem do caso, gera as faixas visuais para manter na tela
            faixas_visuais = res["faixas"]
            if not faixas_visuais and img is not None:
                faixas_visuais = atlas.recortar_por_vaos(img) if recorte == "vaos" else atlas.recortar_fixo(img)

            mem = memoria_sistema()
            cmp = comparar(res, caso)

            # Registra em sem2/execucoes.jsonl
            try:
                reg = {
                    "quando": datetime.now().isoformat(timespec="seconds"),
                    "commit": commit_atual(),
                    "maquina": info_maquina(),
                    "imagem": f"{conj}/{nome}" if not img_b64 else "upload",
                    "modelo": modelo,
                    "linhas": res["linhas"],
                    "diagnostico": res["diagnostico"],
                    "linha_quebra": res["linha_quebra"],
                    "categoria": res["categoria"],
                    "pista": res["pista"],
                    "t_foto_a_pista_s": round(res["t_total"], 3),
                    "t_carga_ocr_s": T_CARGA_OCR,
                    "t_comando_s": round(res["t_total"] + T_CARGA_OCR, 3),
                    "pico_python_bytes": mem["pico_python_bytes"],
                    "qwen_size_bytes": mem["qwen_size_bytes"],
                    "qwen_rss_bytes": mem["qwen_rss_bytes"],
                }
                with open(RAIZ / "sem2" / "execucoes.jsonl", "a", encoding="utf-8") as f:
                    f.write(json.dumps(reg, ensure_ascii=False) + "\n")
            except OSError:
                pass

            self._json({
                "linhas": res["linhas"],
                "faixas_b64": [img_para_b64(f) for f in faixas_visuais],
                "diagnostico": res["diagnostico"],
                "linha_quebra": res["linha_quebra"],
                "diag_texto": res["diag_texto"],
                "categoria": res["categoria"],
                "pista": res["pista"],
                "pista_da_valor": res["pista_da_valor"],
                "t_ocr_s": round(res["t_ocr"], 2),
                "t_total_s": round(res["t_total"], 2),
                "t_carga_ocr_s": T_CARGA_OCR,
                "memoria": mem,
                "gabarito": cmp,
            })
            return

        if u.path == "/api/atlas":
            cat = payload.get("categoria")
            ex = payload.get("exercicio", "Eq. 1º grau")
            sem = payload.get("semana", "Semana 45")
            if cat:
                ATLAS_TURMA.append({"categoria": cat, "exercicio": ex, "semana": sem})
            self._json({"atlas_turma": ATLAS_TURMA})
            return

        self.send_error(404, "Rota POST nao encontrada")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--porta", type=int, default=8502)
    args = ap.parse_args()
    print("Carregando o TrOCR na memória para resposta rápida na demo...")
    obter_ocr()
    servidor = ThreadingHTTPServer(("127.0.0.1", args.porta), Handler)
    print(f"Interface React do Atlas do Erro rodando em: http://localhost:{args.porta}")
    servidor.serve_forever()


if __name__ == "__main__":
    main()
