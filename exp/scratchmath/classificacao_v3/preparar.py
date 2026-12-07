"""Congela fontes e folds antes de executar as novas classificacoes."""
import hashlib
import json
from datetime import datetime
from pathlib import Path
import re

from sklearn.model_selection import GroupKFold

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
SEED = 20261207


def ler(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def main():
    target = HERE / "particoes.json"
    if target.exists():
        raise SystemExit("particoes.json ja existe; nao sobrescrever a particao apos observar resultados.")
    data = ler(BASE / "dados/escopo_1grau.jsonl")
    groups = [hashlib.sha256(re.sub(r"\s+", "",r["question"].lower()).encode()).hexdigest() for r in data]
    splitter = GroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    folds = {}
    for fold, (train,test) in enumerate(splitter.split(data,groups=groups)):
        assert not set(groups[i] for i in train) & set(groups[i] for i in test)
        for i in test:
            folds[str(data[i]["idx"])] = {"fold":fold, "grupo":groups[i], "question_id":data[i]["question_id"]}
    sources = ["dados/escopo_1grau.jsonl","resultados_v2/OCR_qwen25vl_3b.jsonl",
               "resultados_v2/V2_A1_regra.jsonl","resultados_v2/V2_A2_atlas_qwen25_1.5b.jsonl",
               "resultados_v2/V2_A4_atlas_qwen25_7b.jsonl"]
    manifest = {"criado_em":datetime.now().astimezone().isoformat(), "semente":SEED,
                "n_folds":5,"n":len(data),"particoes":folds,
                "fontes_sha256":{s:hashlib.sha256((BASE/s).read_bytes()).hexdigest() for s in sources}}
    target.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
    print(f"Congelados {len(data)} casos, {len(set(groups))} grupos e 5 folds.")


if __name__ == "__main__": main()
