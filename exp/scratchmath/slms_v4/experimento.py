"""Inferência local V4: entradas permitidas, configuração congelada e cache auditável."""
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import subprocess
import sys
import time

import httpx

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
REPO = HERE.parents[2]
sys.path.append(str(BASE))
from categorias import CATEGORIAS_SCRATCHMATH, CODIGOS_VALIDOS

MODELS = ['qwen2.5:1.5b', 'phi4-mini:3.8b', 'gemma3:4b']
OPTIONS = {'temperature': 0, 'seed': 20261208, 'num_ctx': 4096, 'num_predict': 384}
URL = 'http://127.0.0.1:11434'


def json_text(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def digest(value):
    return hashlib.sha256(value).hexdigest()


def read_rows(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def write_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')


def contexto_permitido(row, pt, ocr):
    analysis = ocr['ancorado']
    return {
        'enunciado': pt['question_pt'],
        'linhas_transcritas_da_foto': ocr['linhas_ocr'],
        'sequencia_ancorada': ocr['seq_ancorada'],
        'resposta_final_aluno': row['student_answer'],
        'analise_sympy': {k: analysis.get(k) for k in ['status_sympy', 'linha_quebra', 'diag_texto']},
    }


def configuracao():
    definitions = '\n'.join(f"{c['codigo']}: {c['descricao']}" for c in CATEGORIAS_SCRATCHMATH)
    shared = (
        'Você é um tutor diagnóstico de matemática. Analise o enunciado, os passos e a resposta DO ALUNO. '
        'A transcrição pode conter erros do leitor; não confunda falha de OCR com erro de cópia cometido pelo aluno. '
        'A sequência ancorada acrescenta o enunciado e a resposta do aluno às linhas reconhecidas. '
        'Ela não é uma solução correta de referência. O SymPy localiza inconsistências, mas não prova sua causa. '
        'Considere o contexto inteiro e não presuma que todo erro de sinal é desatenção ou falta de conhecimento. '
    )
    return {
        'models': MODELS, 'options': OPTIONS, 'timeout_s': 180, 'keep_alive': '2m',
        'classification_system': shared +
            'Classifique a causa principal em EXATAMENTE UMA das sete categorias originais abaixo. '
            'Não resolva o exercício para o aluno. Retorne apenas JSON com categoria_erro, evidencia '
            '(descrição curta do que é observável) e incerto (true se a causa estiver ambígua). '
            'Mesmo quando incerto, escolha a hipótese mais sustentada.\n'+definitions,
        'hint_system': shared +
            'Sua tarefa é escrever APENAS UMA pergunta orientadora curta em português, até quarenta palavras, '
            'terminada em interrogação, para o aluno revisar o raciocínio. Se a leitura for insuficiente, '
            'peça conferência em vez de inventar o diagnóstico. NUNCA forneça resposta, valor da incógnita '
            'ou uma linha corrigida. Não use algarismos, valores numéricos por extenso ou equações. '
            'Não diagnostique a capacidade mental do aluno. Retorne apenas JSON com pista.',
        'schemas': {
            'classificacao': {'type': 'object', 'properties': {
                'categoria_erro': {'type': 'string', 'enum': CODIGOS_VALIDOS},
                'evidencia': {'type': 'string', 'minLength': 1, 'maxLength': 360},
                'incerto': {'type': 'boolean'}},
                'required': ['categoria_erro', 'evidencia', 'incerto'], 'additionalProperties': False},
            'pista': {'type': 'object', 'properties': {
                'pista': {'type': 'string', 'minLength': 1, 'maxLength': 340}},
                'required': ['pista'], 'additionalProperties': False},
        },
    }


def validar_saida(task, data):
    if not isinstance(data, dict): return False
    if task == 'classificacao':
        return (set(data) == {'categoria_erro', 'evidencia', 'incerto'} and
                data['categoria_erro'] in CODIGOS_VALIDOS and
                isinstance(data['evidencia'], str) and 1 <= len(data['evidencia']) <= 360 and
                type(data['incerto']) is bool)
    return set(data) == {'pista'} and isinstance(data['pista'], str) and 1 <= len(data['pista']) <= 340


def preparar():
    target = HERE/'manifesto.json'
    if target.exists(): raise ValueError('Manifesto já existe; não sobrescrever protocolo congelado.')
    rows = read_rows(BASE/'dados/escopo_1grau.jsonl')
    translations = {r['question_id']: r for r in read_rows(BASE/'dados/middle_pt.jsonl')}
    readings = {r['question_id']: r for r in read_rows(BASE/'resultados_v2/OCR_qwen25vl_3b.jsonl')}
    folds = json.loads((BASE/'classificacao_v3/particoes.json').read_text())['particoes']
    assert len(rows) == len({r['question_id'] for r in rows}) == 57
    inputs, labels = [], []
    for row in sorted(rows, key=lambda r: r['idx']):
        idx, qid = row['idx'], row['question_id']
        pt, ocr = translations[qid], readings[qid]
        assert isinstance(pt['question_pt'], str) and pt['question_pt'].strip()
        assert folds[str(idx)]['question_id'] == qid
        context = contexto_permitido(row, pt, ocr)
        inputs.append({'idx': idx, 'question_id': qid, 'context': context,
                       'input_hash': digest(json_text(context).encode())})
        labels.append({'idx': idx, 'question_id': qid, 'gt': row['error_category_codigo'],
                       'fold': folds[str(idx)]['fold'], 'grupo': folds[str(idx)]['grupo'],
                       'elegivel_v3': ocr['ancorado']['status_sympy'] == 'quebra'})
    for name, data in [('casos', inputs), ('rotulos', labels)]:
        (HERE/f'entradas/{name}.jsonl').write_text(''.join(json_text(r)+'\n' for r in data))
    write_json(HERE/'entradas/config.json', configuracao())
    source = REPO/'plataforma/backend/pistas.py'
    tree = ast.parse(source.read_text())
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'pista_permitida')
    (HERE/'entradas/filtro_pistas.py').write_text('import re\n\n'+ast.get_source_segment(source.read_text(), node)+'\n')
    paths = [BASE/'dados/escopo_1grau.jsonl', BASE/'dados/middle_pt.jsonl',
             BASE/'resultados_v2/OCR_qwen25vl_3b.jsonl', BASE/'classificacao_v3/particoes.json',
             BASE/'categorias.py', source, HERE/'PROTOCOLO.md', HERE/'experimento.py', HERE/'avaliar.py',
             HERE/'requirements.txt', HERE/'requirements-lock.txt']
    paths += sorted((HERE/'entradas').glob('*'))
    manifest = {'n': 57, 'elegiveis_v3': sum(r['elegivel_v3'] for r in labels),
                'fontes_sha256': {str(p.relative_to(REPO)): digest(p.read_bytes()) for p in paths if p.is_file()}}
    manifest['run_id'] = digest(json_text(manifest).encode())
    write_json(target, manifest)
    print('Congelado:', manifest['run_id'], 'N=', len(inputs), flush=True)


def verificar_manifesto():
    manifest = json.loads((HERE/'manifesto.json').read_text())
    for name, expected in manifest['fontes_sha256'].items():
        if digest((REPO/name).read_bytes()) != expected: raise ValueError(f'Fonte alterada: {name}')
    body = {k: v for k, v in manifest.items() if k != 'run_id'}
    if digest(json_text(body).encode()) != manifest['run_id']: raise ValueError('Manifesto alterado')
    return manifest


def carregar_cache(path, run_id):
    out = {}
    if not Path(path).exists(): return out
    for row in read_rows(path):
        if row.get('run_id') != run_id: raise ValueError('Cache de outro protocolo')
        if row['idx'] in out: raise ValueError('Cache com idx duplicado')
        out[row['idx']] = row
    return out


def model_slug(name): return name.replace(':', '_').replace('.', '_')


def coletar_memoria(client, model):
    try:
        ps = client.get(URL+'/api/ps'); ps.raise_for_status()
        body = ps.json()
        if not isinstance(body, dict) or not isinstance(body.get('models'), list):
            raise ValueError('Envelope de memória inválido')
        if not all(isinstance(m, dict) for m in body['models']):
            raise ValueError('Registro de memória inválido')
        memory = next((m for m in body['models'] if m.get('name') == model), None)
        return memory, None if memory else 'Modelo não reportado em /api/ps'
    except Exception as error:
        # A telemetria é auxiliar: jamais descartar uma inferência por sua falha.
        return None, f'{type(error).__name__}: {error}'


def hardware():
    result = {'platform': platform.system(), 'machine': platform.machine(), 'python': platform.python_version(),
              'httpx': importlib.metadata.version('httpx')}
    if sys.platform == 'darwin':
        for key, syskey in [('cpu', 'machdep.cpu.brand_string'), ('ram_bytes', 'hw.memsize')]:
            response = subprocess.run(['sysctl', '-n', syskey], capture_output=True, text=True, timeout=5)
            if response.returncode == 0: result[key] = response.stdout.strip()
    return result


def rodar(only=None):
    manifest = verificar_manifesto()
    config = json.loads((HERE/'entradas/config.json').read_text())
    cases = read_rows(HERE/'entradas/casos.jsonl')
    registry_path = HERE/'resultados/modelos.json'
    registry = json.loads(registry_path.read_text()) if registry_path.exists() else {}
    if only and only not in MODELS: raise ValueError('Modelo fora do protocolo')
    with httpx.Client(timeout=httpx.Timeout(config['timeout_s'], connect=10)) as client:
        version = client.get(URL+'/api/version'); version.raise_for_status()
        runtime = {'ollama': version.json(), 'hardware': hardware(), 'run_id': manifest['run_id']}
        write_json(HERE/'resultados/ambiente.json', runtime)
        for model in config['models']:
            if only and model != only: continue
            tags = client.get(URL+'/api/tags'); tags.raise_for_status()
            meta = next((m for m in tags.json()['models'] if m['name'] == model), None)
            if not meta: raise ValueError(f'Instale antes de continuar: ollama pull {model}')
            if model in registry and registry[model]['digest'] != meta['digest']:
                raise ValueError(f'Digest mudou: {model}')
            registry[model] = meta
            write_json(registry_path, registry)
            print('MODELO', model, meta['digest'], flush=True)
            for task in ['classificacao', 'pista']:
                output = HERE/f'resultados/{task}_{model_slug(model)}.jsonl'
                cache = carregar_cache(output, manifest['run_id'])
                if not set(cache).issubset({r['idx'] for r in cases}): raise ValueError('Cache contém caso desconhecido')
                for case in cases:
                    if case['idx'] in cache:
                        old = cache[case['idx']]
                        if old['input_hash'] != case['input_hash'] or old['model_digest'] != meta['digest']:
                            raise ValueError('Cache incompatível com entrada/modelo')
                        continue
                    system = config['classification_system' if task == 'classificacao' else 'hint_system']
                    payload = {'model': model, 'messages': [{'role': 'system', 'content': system},
                               {'role': 'user', 'content': json_text(case['context'])}],
                               'format': config['schemas'][task], 'stream': False,
                               'options': config['options'], 'keep_alive': config['keep_alive']}
                    record = {'idx': case['idx'], 'question_id': case['question_id'], 'task': task,
                              'model': model, 'model_digest': meta['digest'], 'run_id': manifest['run_id'],
                              'input_hash': case['input_hash'], 'request_hash': digest(json_text(payload).encode()),
                              'at': datetime.now(timezone.utc).isoformat(), 'valid': False, 'error': None}
                    start = time.perf_counter()
                    try:
                        response = client.post(URL+'/api/chat', json=payload)
                        record['http_status'] = response.status_code
                        response.raise_for_status()
                        body = response.json()
                        record['response'] = body
                        data = json.loads(body['message']['content'])
                        record['parsed'] = data
                        record['valid'] = validar_saida(task, data)
                        if not record['valid']: record['error'] = 'Saída fora do contrato'
                    except Exception as error:
                        record['error'] = f'{type(error).__name__}: {error}'
                    record['wall_s'] = time.perf_counter()-start
                    record['model_memory'], memory_error = coletar_memoria(client, model)
                    if memory_error: record['memory_error'] = memory_error
                    with output.open('a') as file:
                        file.write(json_text(record)+'\n')
                        file.flush()
                    cache[case['idx']] = record
                    print(model, task, f'{len(cache)}/57', f"{record['wall_s']:.2f}s", 'OK' if record['valid'] else record['error'], flush=True)
            unload = client.post(URL+'/api/generate', json={'model': model, 'keep_alive': 0})
            unload.raise_for_status()
            print('DESCARREGADO', model, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['preparar', 'verificar', 'rodar'])
    parser.add_argument('--modelo', choices=MODELS)
    args = parser.parse_args()
    if args.command == 'preparar': preparar()
    elif args.command == 'verificar': print(verificar_manifesto()['run_id'])
    else: rodar(args.modelo)
