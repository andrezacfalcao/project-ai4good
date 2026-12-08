"""Recupera a foto original e SOMENTE entradas do aluno do experimento existente."""
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT.parent / "exp/scratchmath"
QUESTION_ID = "a0916973ce57681ca8bddd2cae12d15d"
DATASET = "https://huggingface.co/datasets/songdj/ScratchMath"


def prepare():
    source = EXPERIMENT / "resultados_v2/OCR_qwen25vl_3b.jsonl"
    recorded = next(json.loads(s) for s in source.read_text().splitlines()
                    if json.loads(s)["question_id"] == QUESTION_ID)
    url = "https://datasets-server.huggingface.co/rows?dataset=songdj%2FScratchMath&config=middle&split=train&offset=0&length=1"
    with urllib.request.urlopen(url, timeout=45) as response:
        row = json.load(response)["rows"][0]["row"]
    assert row["question_id"] == QUESTION_ID
    with urllib.request.urlopen(row["student_scratchwork"]["src"], timeout=45) as response:
        image = response.read()
    target = ROOT / "frontend/public/scratchmath" / f"000_{QUESTION_ID}.jpg"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(image)  # Bytes originais, sem edição.
    # Lista permitida explícita: nunca exportar answer, solution, categorias ou explicações.
    data = {
        "question_id": QUESTION_ID, "idx": 0, "dataset": "songdj/ScratchMath",
        "subset": "middle", "split": "train", "dataset_url": DATASET,
        "license": "CC-BY-NC-SA-4.0", "image_sha256": hashlib.sha256(image).hexdigest(),
        "image": f"/scratchmath/{target.name}", "source": "scratchmath",
        "model": "qwen2.5vl:3b", "ocr_lines": recorded["linhas_ocr"],
        "lines": recorded["seq_ancorada"],
        "line_sources": ["Enunciado", "Transcrição Qwen", "Transcrição Qwen", "Resposta do aluno"],
        "experiment": "exp/scratchmath/resultados_v2/OCR_qwen25vl_3b.jsonl",
        "experiment_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "description": "Amostra real 000 do ScratchMath. Leitura registrada no Ciclo 2, com enunciado e resposta do aluno acrescentados, como na avaliação ancorada. Confira as linhas antes de seguir."
    }
    (ROOT / "dados").mkdir(exist_ok=True)
    (ROOT / "dados/exemplo.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    print(f"ScratchMath 000: {len(image)} bytes; {len(data['lines'])} linhas; sem gabarito exportado.")


if __name__ == "__main__":
    prepare()
