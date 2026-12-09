"""Checagem de completude e correspondência dos pedidos ao protocolo congelado."""
import json

from experimento import HERE, MODELS, carregar_cache, digest, json_text, model_slug, read_rows, validar_saida, verificar_manifesto, write_json


def main():
    manifest = verificar_manifesto()
    cases = {r['idx']: r for r in read_rows(HERE/'entradas/casos.jsonl')}
    config = json.loads((HERE/'entradas/config.json').read_text())
    registry = json.loads((HERE/'resultados/modelos.json').read_text())
    summary = {'run_id': manifest['run_id'], 'n_amostras': len(cases), 'tarefas': {}, 'total_chamadas': 0}
    assert len(cases) == manifest['n'] == 57
    for case in cases.values():
        assert set(case['context']) == {'enunciado', 'linhas_transcritas_da_foto', 'sequencia_ancorada',
                                        'resposta_final_aluno', 'analise_sympy'}
        assert set(case['context']['analise_sympy']) == {'status_sympy', 'linha_quebra', 'diag_texto'}
        assert digest(json_text(case['context']).encode()) == case['input_hash']
    for model in MODELS:
        for task in ['classificacao', 'pista']:
            rows = carregar_cache(HERE/f'resultados/{task}_{model_slug(model)}.jsonl', manifest['run_id'])
            assert set(rows) == set(cases), (model, task, len(rows))
            for idx, row in rows.items():
                case = cases[idx]
                assert row['question_id'] == case['question_id']
                assert row['input_hash'] == case['input_hash']
                assert row['model'] == model and row['task'] == task
                assert row['model_digest'] == registry[model]['digest']
                response = row.get('response')
                if row['valid']:
                    assert isinstance(response, dict) and response.get('model') == model
                    assert response.get('done') is True
                    parsed = json.loads(response['message']['content'])
                    assert parsed == row['parsed'] and validar_saida(task, parsed)
                memory = row.get('model_memory')
                if isinstance(memory, dict) and memory.get('digest'):
                    assert memory['digest'].removeprefix('sha256:') == registry[model]['digest']
                system = config['classification_system' if task == 'classificacao' else 'hint_system']
                payload = {'model': model, 'messages': [{'role': 'system', 'content': system},
                           {'role': 'user', 'content': json_text(case['context'])}],
                           'format': config['schemas'][task], 'stream': False,
                           'options': config['options'], 'keep_alive': config['keep_alive']}
                assert row['request_hash'] == digest(json_text(payload).encode()), (model, task, idx)
            name = f'{task}/{model}'
            summary['tarefas'][name] = {'n': len(rows), 'validos': sum(r['valid'] for r in rows.values()),
                                       'falhas_http': sum(r.get('http_status') != 200 for r in rows.values())}
            summary['total_chamadas'] += len(rows)
    assert summary['total_chamadas'] == 342
    with (HERE/'resultados/revisao_pistas.csv').open(newline='') as file:
        import csv
        review = list(csv.DictReader(file))
    assert len(review) == 171
    assert len({(r['caso'], r['modelo_oculto']) for r in review}) == 171
    summary['integridade'] = '57 casos e pedidos reconstruídos por modelo/tarefa; hashes conferidos; apenas campos permitidos enviados'
    write_json(HERE/'resultados/verificacao.json', summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__': main()
