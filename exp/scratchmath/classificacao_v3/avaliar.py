"""Executa o protocolo fixado, sem chamadas aos LLMs e sem alterar dados anteriores."""
from collections import Counter
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import time

import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.tree import DecisionTreeClassifier, export_text

from metodos import features, regex_simples, simbolica
from preparar import BASE, HERE, ler

sys.path.insert(0,str(BASE))
from categorias import CODIGOS_VALIDOS

ABSTAIN = "abstencao"


def obter_par(record, mode):
    detail = record[mode]
    if detail["status_sympy"] != "quebra": return None
    seq = record["seq_ancorada"] if mode == "ancorado" else record["linhas_ocr"]
    k = detail["linha_quebra"]
    assert isinstance(k,int) and 2 <= k <= len(seq)
    return seq[k-2],seq[k-1]


def metricas(y,pred,eligible):
    cover = [i for i,p in enumerate(pred) if p is not None]
    labels = [p or ABSTAIN for p in pred]
    hits = sum(a==b for a,b in zip(y,pred))
    return {"acertos":hits, "n":len(y), "acuracia":hits/len(y),
            "respondidos":len(cover), "cobertura":len(cover)/len(y),
            "acuracia_respondidos":sum(y[i]==pred[i] for i in cover)/len(cover) if cover else None,
            "n_elegiveis":len(eligible), "acuracia_elegiveis":sum(y[i]==pred[i] for i in eligible)/len(eligible) if eligible else None,
            "f1_macro_7":f1_score(y,labels,labels=CODIGOS_VALIDOS,average="macro",zero_division=0),
            "matriz_confusao":confusion_matrix(y,labels,labels=CODIGOS_VALIDOS+[ABSTAIN]).tolist(),
            "distribuicao_prevista":dict(Counter(labels))}


def intervalo_diferenca(y,pred,reference,groups,seed):
    rng = np.random.default_rng(seed)
    dif = np.array([int(p==t)-int(r==t) for t,p,r in zip(y,pred,reference)])
    unique = sorted(set(groups))
    members = {g:np.flatnonzero(np.array(groups)==g) for g in unique}
    values=[]
    for _ in range(2000):
        ix=np.concatenate([members[g] for g in rng.choice(unique,len(unique),replace=True)])
        values.append(float(dif[ix].mean()))
    return {"delta":float(dif.mean()),"ic95":[float(x) for x in np.quantile(values,[.025,.975])],
            "reamostras":2000, "unidade":"grupo de enunciado"}


def executar(mode, data, records, manifest, out):
    y=[r["error_category_codigo"] for r in data]
    folds=[manifest["particoes"][str(r["idx"])]["fold"] for r in data]
    groups=[manifest["particoes"][str(r["idx"])]["grupo"] for r in data]
    pairs=[obter_par(records[r["idx"]],mode) for r in data]
    eligible=[i for i,p in enumerate(pairs) if p is not None]
    current=[records[r["idx"]][mode].get("categoria_scratchmath") for r in data]
    preds={"regra_v2":current,
           "regex":[regex_simples(*p) if p else None for p in pairs],
           "simbolica_estrutural":[simbolica(*p)["categoria"] if p else None for p in pairs]}
    feature_rows={i:features(*pairs[i]) for i in eligible}
    details=[]
    for name,weight in (("arvore",None),("arvore_balanceada","balanced")):
        p=[None]*len(data)
        for fold in range(manifest["n_folds"]):
            train=[i for i in eligible if folds[i]!=fold]
            test=[i for i in eligible if folds[i]==fold]
            assert not set(groups[i] for i in train) & set(groups[i] for i in test)
            if not test or not train: continue
            vectorizer=DictVectorizer(sparse=False)
            xtrain=vectorizer.fit_transform([feature_rows[i] for i in train])
            xtest=vectorizer.transform([feature_rows[i] for i in test])
            tree=DecisionTreeClassifier(max_depth=3,min_samples_leaf=3,class_weight=weight,random_state=manifest["semente"])
            tree.fit(xtrain,[y[i] for i in train])
            for i,guess in zip(test,tree.predict(xtest)): p[i]=str(guess)
            (out/f"{mode}_{name}_fold{fold}.txt").write_text(export_text(tree,feature_names=list(vectorizer.get_feature_names_out())))
            details.append({"metodo":name,"fold":fold,"treino_idx":[data[i]["idx"] for i in train],
                            "teste_idx":[data[i]["idx"] for i in test],"classes_treino":dict(Counter(y[i] for i in train))})
        preds[name]=p
    majority=[None]*len(data)
    for i in eligible:
        train=[j for j in eligible if folds[j]!=folds[i]]
        majority[i]=Counter(y[j] for j in train).most_common(1)[0][0] if train else None
    preds["majoritaria_mesma_porta"]=majority
    # Referencia descritiva em todas as folhas, sem a limitacao da porta SymPy.
    preds["chute_calculo_57"]=["erro_calculo"]*len(data)
    if mode=="ancorado":
        for name,path in (("qwen_1.5b_cache","V2_A2_atlas_qwen25_1.5b.jsonl"),("qwen_7b_cache","V2_A4_atlas_qwen25_7b.jsonl")):
            cache={r["idx"]:r for r in ler(BASE/"resultados_v2"/path)}
            preds[name]=[cache[r["idx"]].get("categoria_scratchmath") for r in data]
    summary={name:metricas(y,p,eligible) for name,p in preds.items()}
    for name,p in preds.items():
        summary[name]["diferenca_regra_v2"]=intervalo_diferenca(y,p,current,groups,manifest["semente"])
    observed=[]
    for i,row in enumerate(data):
        observed.append({"idx":row["idx"],"question_id":row["question_id"],"grupo":groups[i],"fold":folds[i],
                         "gt":y[i],"elegivel":i in eligible,"par":pairs[i],
                         "predicoes":{name:p[i] for name,p in preds.items()},
                         "explicacao_simbolica":simbolica(*pairs[i]) if pairs[i] else None})
    (out/f"{mode}_predicoes.json").write_text(json.dumps(observed,ensure_ascii=False,indent=2)+"\n")
    (out/f"{mode}_treinos.json").write_text(json.dumps(details,ensure_ascii=False,indent=2)+"\n")
    return summary


def main():
    manifest=json.loads((HERE/"particoes.json").read_text())
    for name,want in manifest["fontes_sha256"].items():
        assert hashlib.sha256((BASE/name).read_bytes()).hexdigest()==want, f"Fonte alterada: {name}"
    data=ler(BASE/"dados/escopo_1grau.jsonl")
    records={r["idx"]:r for r in ler(BASE/"resultados_v2/OCR_qwen25vl_3b.jsonl")}
    assert all(records[r["idx"]]["gt_codigo"]==r["error_category_codigo"] for r in data)
    out=HERE/"resultados"
    out.mkdir(exist_ok=True)
    start=time.perf_counter()
    results={mode:executar(mode,data,records,manifest,out) for mode in ("ancorado","puro")}
    meta={"resultados":results,"suporte_gt":dict(Counter(r["error_category_codigo"] for r in data)),
          "pacotes":{p:importlib.metadata.version(p) for p in ("scikit-learn","sympy","numpy")},
          "tempo_s":time.perf_counter()-start,"fontes_sha256":manifest["fontes_sha256"],
          "codigo_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in HERE.glob('*.py')},
          "semente":manifest["semente"]}
    (out/"metricas.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2)+"\n")
    lines=["# Resultados V3 · classificacao por regras e arvores","",
           "57 folhas reais do ScratchMath; mesmas transcricoes Qwen2.5-VL 3B ja salvas.",
           "Arvores avaliadas fora do treino, em cinco folds fixos por enunciado. Estudo exploratorio.",""]
    for mode,methods in results.items():
        lines += [f"## {mode}","", "| Metodo | Acertos/57 | Cobertura | Acerto nos elegiveis | F1 macro (7) | Delta vs regra V2, IC 95% |",
                  "| --- | --- | --- | --- | --- | --- |"]
        for name,m in methods.items():
            d=m['diferenca_regra_v2']; lo,hi=d['ic95']
            lines.append(f"| {name} | {m['acertos']}/57 ({m['acuracia']:.1%}) | {m['respondidos']}/57 | {m['acuracia_elegiveis']:.1%} | {m['f1_macro_7']:.3f} | {100*d['delta']:+.1f} pp [{100*lo:+.1f}; {100*hi:+.1f}] |")
        lines.append("")
    lines += ["## Interpretacao e limites","",
              "- Nenhum gabarito, solucao ou explicacao do dataset entra nas features. As particoes e hashes estao em `../particoes.json`.",
              "- Ancorado inclui enunciado e resposta do aluno; puro usa so a transcricao. Encontrar quebra nao comprova acertar sua linha.",
              "- Chute em todas as folhas tem cobertura diferente; a linha `majoritaria_mesma_porta` controla essa diferenca.",
              "- Intervalos sao bootstrap exploratorio de predicoes fora do treino; nao incorporam toda a incerteza do treinamento.",
              "- Ha classes com um unico caso e classe ausente. Nao e possivel validar todas as sete causas com este recorte.",
              "- Operacao errada nao identifica sozinha desatencao, desconhecimento ou erro de copia.",
              "- Dados ja explorados no projeto: nao sao teste externo intocado. Sem afinacao apos a leitura desta tabela.",
              "- Nao foram medidas qualidade da pista, seguranca pedagogica ou aprendizagem."]
    (out/"relatorio.md").write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__ == "__main__": main()
