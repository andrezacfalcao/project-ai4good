"""Avalia saídas congeladas; não fornece gabarito aos modelos e não chama outro juiz."""
from collections import Counter
import csv
import importlib.util
import json
import math
from pathlib import Path
import random
import statistics

from experimento import HERE, MODELS, CODIGOS_VALIDOS, carregar_cache, model_slug, read_rows, verificar_manifesto, write_json


def metricas_classes(truth, predicted):
    if len(truth) != len(predicted) or not truth: raise ValueError('Vetores incompatíveis ou vazios')
    labels = CODIGOS_VALIDOS
    by_class = {}
    for label in labels:
        tp = sum(t == p == label for t, p in zip(truth, predicted))
        fp = sum(t != label and p == label for t, p in zip(truth, predicted))
        fn = sum(t == label and p != label for t, p in zip(truth, predicted))
        support = sum(t == label for t in truth)
        by_class[label] = {'suporte': support, 'precisao': tp/(tp+fp) if tp+fp else 0,
                           'recall': tp/(tp+fn) if tp+fn else 0, 'f1': 2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0}
    hits = sum(t == p for t, p in zip(truth, predicted))
    emitted = sum(p in labels for p in predicted)
    present = [v['f1'] for v in by_class.values() if v['suporte']]
    matrix_labels = labels+['sem_resposta']
    matrix = [[sum(t == a and (p if p in labels else 'sem_resposta') == b for t, p in zip(truth, predicted))
               for b in matrix_labels] for a in matrix_labels]
    return {'n': len(truth), 'acertos': hits, 'acuracia': hits/len(truth), 'respondidos': emitted,
            'cobertura': emitted/len(truth), 'f1_macro_7': sum(v['f1'] for v in by_class.values())/7,
            'f1_macro_classes_presentes': statistics.mean(present), 'por_classe': by_class,
            'rotulos_matriz': matrix_labels, 'matriz_confusao': matrix,
            'distribuicao_prevista': dict(Counter(p or 'sem_resposta' for p in predicted))}


def quantile(values, q):
    ordered = sorted(values)
    index = (len(ordered)-1)*q
    lo, hi = int(index), min(int(index)+1, len(ordered)-1)
    return ordered[lo]+(ordered[hi]-ordered[lo])*(index-lo)


def diferenca_pareada(hits, reference, groups, repetitions=2000):
    if not len(hits) == len(reference) == len(groups) or not hits: raise ValueError('Pareamento inválido')
    delta = [int(h)-int(r) for h, r in zip(hits, reference)]
    unique = sorted(set(groups))
    members = {g: [i for i, group in enumerate(groups) if group == g] for g in unique}
    rng = random.Random(20261208)
    samples = []
    for _ in range(repetitions):
        indices = [i for g in rng.choices(unique, k=len(unique)) for i in members[g]]
        samples.append(statistics.mean(delta[i] for i in indices))
    return {'delta': statistics.mean(delta), 'ic95': [quantile(samples, .025), quantile(samples, .975)],
            'ganhos': sum(d == 1 for d in delta), 'perdas': sum(d == -1 for d in delta),
            'reamostras': repetitions, 'unidade': 'grupo de enunciado'}


def tempos(rows):
    walls = [r['wall_s'] for r in rows]
    def number(value):
        return value if type(value) in (int, float) and math.isfinite(value) and value >= 0 else None
    bodies = [r['response'] if isinstance(r.get('response'), dict) else {} for r in rows]
    loads = [v/1e9 for b in bodies if (v := number(b.get('load_duration'))) is not None]
    evaluation = [v/1e9 for b in bodies if (v := number(b.get('eval_duration'))) is not None]
    paired = [(number(b.get('eval_count')), number(b.get('eval_duration'))) for b in bodies]
    paired = [(count, duration/1e9) for count, duration in paired if count is not None and duration is not None and duration > 0]
    prompts = [v for b in bodies if (v := number(b.get('prompt_eval_count'))) is not None]
    memory = [r['model_memory'] if isinstance(r.get('model_memory'), dict) else {} for r in rows]
    sizes = [v for m in memory if (v := number(m.get('size'))) is not None]
    vrams = [v for m in memory if (v := number(m.get('size_vram'))) is not None]
    return {'media_s': statistics.mean(walls), 'mediana_s': statistics.median(walls), 'p95_s': quantile(walls, .95),
            'carga_media_s': statistics.mean(loads) if loads else None,
            'geracao_media_s': statistics.mean(evaluation) if evaluation else None,
            'tokens_s': sum(p[0] for p in paired)/sum(p[1] for p in paired) if paired else None,
            'tokens_prompt_max': max(prompts, default=None), 'telemetria_carga_ausente': len(rows)-len(loads),
            'ollama_size_max_bytes': max(sizes, default=None),
            'ollama_size_vram_max_bytes': max(vrams, default=None),
            'falhas_memoria': sum(not m for m in memory)}


def salvar_formulario(path, review):
    try:
        file = Path(path).open('x', newline='')
    except FileExistsError:
        return False
    with file:
        writer = csv.DictWriter(file, fieldnames=list(review[0])); writer.writeheader(); writer.writerows(review)
    return True


def executar():
    manifest = verificar_manifesto()
    truth_rows = read_rows(HERE/'entradas/rotulos.jsonl')
    cases = {r['idx']: r for r in read_rows(HERE/'entradas/casos.jsonl')}
    ids = [r['idx'] for r in truth_rows]
    y = [r['gt'] for r in truth_rows]
    groups = [r['grupo'] for r in truth_rows]
    eligible = [i for i, r in enumerate(truth_rows) if r['elegivel_v3']]
    spec = importlib.util.spec_from_file_location('filtro_congelado', HERE/'entradas/filtro_pistas.py')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    metrics, predictions, review = {}, {}, []
    models = json.loads((HERE/'resultados/modelos.json').read_text())
    blind_models = MODELS.copy(); random.Random(20261208).shuffle(blind_models)
    aliases = {name: chr(65+i) for i, name in enumerate(blind_models)}
    for model in MODELS:
        classified = carregar_cache(HERE/f'resultados/classificacao_{model_slug(model)}.jsonl', manifest['run_id'])
        hints = carregar_cache(HERE/f'resultados/pista_{model_slug(model)}.jsonl', manifest['run_id'])
        if set(classified) != set(ids) or set(hints) != set(ids):
            raise ValueError(f'Execução incompleta de {model}: {len(classified)} classificações e {len(hints)} pistas')
        for task, cache in [('classificacao', classified), ('pista', hints)]:
            for idx, row in cache.items():
                if row['input_hash'] != cases[idx]['input_hash'] or row['model_digest'] != models[model]['digest'] or row['task'] != task:
                    raise ValueError(f'Registro incompatível: {model}/{idx}/{task}')
        p = [classified[idx]['parsed']['categoria_erro'] if classified[idx]['valid'] else None for idx in ids]
        predictions[model] = p
        cm = metricas_classes(y, p)
        cm['subconjunto_28'] = metricas_classes([y[i] for i in eligible], [p[i] for i in eligible])
        cm['incertos'] = sum(bool(r['valid'] and r['parsed']['incerto']) for r in classified.values())
        cm['tempo'] = tempos(list(classified.values()))
        cm['json_valido'] = sum(r['valid'] for r in classified.values())
        hm = {'n': 57, 'json_valido': 0, 'passam_filtro': 0, 'pergunta_ate_40_palavras': 0,
              'tempo': tempos(list(hints.values())), 'qualidade_pedagogica': 'Revisão pendente; não inferir do filtro'}
        for idx in ids:
            row = hints[idx]
            text = row.get('parsed', {}).get('pista', '') if row['valid'] else ''
            accepted = bool(text and module.pista_permitida(text))
            question = bool(text.strip().endswith('?') and len(text.split()) <= 40)
            hm['json_valido'] += row['valid']
            hm['passam_filtro'] += accepted
            hm['pergunta_ate_40_palavras'] += question
            review.append({'caso': idx, 'question_id': cases[idx]['question_id'], 'modelo_oculto': aliases[model], 'enunciado': cases[idx]['context']['enunciado'],
                           'linhas': json.dumps(cases[idx]['context']['sequencia_ancorada'], ensure_ascii=False),
                           'pista': text, 'passou_filtro': accepted, 'pergunta_curta': question,
                           'localizada_corretamente': '', 'orientacao_correta': '', 'revela_resposta': '',
                           'portugues_adequado': '', 'observacoes_revisor': ''})
        metrics[model] = {'classificacao': cm, 'pistas': hm}
    fixed = ['erro_calculo']*57
    majority = []
    for row in truth_rows:
        train = [r['gt'] for r in truth_rows if r['fold'] != row['fold']]
        counts = Counter(train)
        majority.append(sorted(counts, key=lambda k: (-counts[k], CODIGOS_VALIDOS.index(k)))[0])
    baseline = {'sempre_calculo': metricas_classes(y, fixed), 'maioria_outros_folds': metricas_classes(y, majority)}
    comparisons = {}
    reference = [p == t for p, t in zip(predictions[MODELS[0]], y)]
    for model in MODELS[1:]:
        comparisons[model] = diferenca_pareada([p == t for p, t in zip(predictions[model], y)], reference, groups)
    report = {'run_id': manifest['run_id'], 'modelos': metrics, 'baselines': baseline, 'diferencas_vs_qwen': comparisons}
    write_json(HERE/'resultados/metricas.json', report)
    write_json(HERE/'resultados/chave_revisao.json', aliases)
    random.Random(20261208).shuffle(review)
    salvar_formulario(HERE/'resultados/revisao_pistas.csv', review)
    write_json(HERE/'resultados/predicoes_pareadas.json', [
        {**r, 'previsoes': {m: predictions[m][i] for m in MODELS}, 'maioria_outros_folds': majority[i]}
        for i, r in enumerate(truth_rows)])
    lines = ['# V4 · resultados locais', '', '57 folhas reais; mesmo contexto nos três modelos; nenhuma nova leitura de imagem.',
             'A categoria verdadeira e a solução do dataset não foram enviadas aos modelos.', '',
             '## Classificação nas sete categorias', '',
             '| Modelo | Acertos/57 | F1 macro (7) | JSON válido | Incertos | Média / mediana / p95 (s) |',
             '|---|---:|---:|---:|---:|---:|']
    for name, value in metrics.items():
        c = value['classificacao']; t = c['tempo']
        lines.append(f"| {name} | {c['acertos']}/57 ({100*c['acuracia']:.1f}%) | {c['f1_macro_7']:.3f} | {c['json_valido']}/57 | {c['incertos']} | {t['media_s']:.2f} / {t['mediana_s']:.2f} / {t['p95_s']:.2f} |")
    for name, value in baseline.items():
        lines.append(f"| {name} | {value['acertos']}/57 ({100*value['acuracia']:.1f}%) | {value['f1_macro_7']:.3f} | — | — | — |")
    lines += ['', '## Diferenças pareadas contra Qwen nesta rodada', '']
    for name, d in comparisons.items():
        lines.append(f"- {name}: {100*d['delta']:+.1f} pontos percentuais; IC exploratório 95% [{100*d['ic95'][0]:+.1f}; {100*d['ic95'][1]:+.1f}]; {d['ganhos']} ganhos e {d['perdas']} perdas.")
    lines += ['', '## Pistas: critérios técnicos, não avaliação pedagógica', '',
              '| Modelo | JSON válido | Passa filtro da plataforma | Pergunta até 40 palavras | Média (s) |',
              '|---|---:|---:|---:|---:|']
    for name, value in metrics.items():
        h = value['pistas']
        lines.append(f"| {name} | {h['json_valido']}/57 | {h['passam_filtro']}/57 | {h['pergunta_ate_40_palavras']}/57 | {h['tempo']['media_s']:.2f} |")
    lines += ['', 'A saída bruta foi avaliada sem substituir por apoio. O filtro não comprova que a pergunta esteja correta, localizada ou pedagogicamente útil.',
              'O formulário `revisao_pistas.csv` tem identificação dos modelos ocultada; campos de avaliação continuam vazios.', '',
              '## Memória informada pelo Ollama', '', '| Modelo | Maior size observado (GB) | Maior size_vram observado (GB) | Pesos em disco (GB) |', '|---|---:|---:|---:|']
    for name, value in metrics.items():
        tasks = [value[t]['tempo'] for t in ['classificacao', 'pistas']]
        def memory_cell(key):
            values = [t[key] for t in tasks if t[key] is not None]
            return f'{max(values)/1e9:.2f}' if values else 'indisponível'
        lines.append(f"| {name} | {memory_cell('ollama_size_max_bytes')} | {memory_cell('ollama_size_vram_max_bytes')} | {models[name]['size']/1e9:.2f} |")
    lines += ['', 'Essas são alocações reportadas pelo serviço, não pico de RAM do sistema. Latências incluem carga quando ocorre; detalhes de geração e carga estão em metricas.json.', '',
              '## Limitações', '', 'Estudo exploratório, sem fine-tuning ou ajuste posterior do prompt. Modelos têm tamanhos diferentes; não atribuir o efeito só à família.',
              'Classes raras e uma ausente; F1 macro de sete classes inclui zero para a classe ausente. Acurácia pode favorecer a categoria majoritária.',
              'O OCR e a tradução permanecem os anteriores e podem estar errados. O subconjunto de 28 com quebra está separado em metricas.json.',
              'Não comparar diretamente com V2/V3: a cobertura e os prompts mudaram. Não houve avaliação de aprendizagem ou piloto com estudantes.']
    (HERE/'resultados/relatorio.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines[:22]))


if __name__ == '__main__': executar()
