import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experimento import contexto_permitido, validar_saida, carregar_cache, coletar_memoria
from avaliar import metricas_classes, diferenca_pareada, tempos, salvar_formulario


class Contratos(unittest.TestCase):
    def test_contexto_nao_recebe_gabarito_mesmo_em_campos_derivados(self):
        row = {'idx': 0, 'question_id': 'id', 'student_answer': '-1/2', 'answer': 'SEGREDO',
               'solution': 'SEGREDO', 'error_category_codigo': 'SEGREDO', 'error_explanation': 'SEGREDO'}
        pt = {**row, 'question_pt': 'Resolver a equação.', 'solution_pt': 'SEGREDO', 'error_explanation_pt': 'SEGREDO'}
        ocr = {'linhas_ocr': ['-6x=-3'], 'seq_ancorada': ['-6x=-3', 'x=-1/2'], 'gt_codigo': 'SEGREDO',
               'ancorado': {'status_sympy': 'quebra', 'linha_quebra': 2, 'diag_texto': 'passagem inconsistente',
                            'categoria_scratchmath': 'SEGREDO', 'dica_aluno': 'SEGREDO'}}
        context = contexto_permitido(row, pt, ocr)
        self.assertNotIn('SEGREDO', json.dumps(context))
        self.assertEqual(context['resposta_final_aluno'], '-1/2')
        changed = copy.deepcopy(ocr)
        changed['gt_codigo'] = 'OUTRO'
        changed['ancorado']['categoria_scratchmath'] = 'OUTRO'
        self.assertEqual(context, contexto_permitido(row, pt, changed))

    def test_saida_invalida_nao_e_reparada_ou_contada_como_categoria(self):
        self.assertFalse(validar_saida('classificacao', {'categoria_erro': 'inventada', 'evidencia': 'a', 'incerto': False}))
        self.assertFalse(validar_saida('classificacao', {'categoria_erro': 'erro_calculo', 'evidencia': 'a', 'incerto': 'false'}))
        self.assertTrue(validar_saida('classificacao', {'categoria_erro': 'erro_calculo', 'evidencia': 'a', 'incerto': False}))

    def test_cache_exige_manifesto_e_chave_unica(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)/'cache.jsonl'
            row = {'idx': 0, 'run_id': 'certo', 'input_hash': 'hash'}
            p.write_text(json.dumps(row)+'\n')
            self.assertEqual(len(carregar_cache(p, 'certo')), 1)
            with self.assertRaises(ValueError): carregar_cache(p, 'outro')
            p.write_text((json.dumps(row)+'\n')*2)
            with self.assertRaises(ValueError): carregar_cache(p, 'certo')

    def test_metrica_inclui_falha_e_classe_ausente(self):
        d = metricas_classes(['erro_calculo', 'erro_atencao'], ['erro_calculo', None])
        self.assertEqual(d['n'], 2)
        self.assertEqual(d['acertos'], 1)
        self.assertEqual(d['cobertura'], .5)
        self.assertAlmostEqual(d['f1_macro_7'], 1/7)
        self.assertEqual(d['por_classe']['erro_compreensao']['suporte'], 0)

    def test_diferenca_pareada_usa_os_mesmos_casos(self):
        d = diferenca_pareada([True, False], [False, True], ['a', 'b'], repetitions=50)
        self.assertEqual(d['delta'], 0)
        self.assertEqual(d['ganhos'], 1)
        self.assertEqual(d['perdas'], 1)

    def test_telemetria_malformada_nao_descarta_inferencia(self):
        for body in [None, [], {}, {'models': None}, {'models': [None]}]:
            client = Mock()
            client.get.return_value.json.return_value = body
            memory, error = coletar_memoria(client, 'modelo')
            self.assertIsNone(memory)
            self.assertIsInstance(error, str)

    def test_tempos_avaliam_falhas_com_envelope_invalido(self):
        for body in [None, [], {'load_duration': 'errado', 'eval_duration': None, 'eval_count': []}]:
            data = tempos([{'wall_s': 2., 'response': body, 'model_memory': {'size': 'inválido'}}])
            self.assertEqual(data['media_s'], 2.)
            self.assertIsNone(data['carga_media_s'])
            self.assertIsNone(data['tokens_s'])
            self.assertIsNone(data['ollama_size_max_bytes'])

    def test_regenerar_formulario_preserva_revisao_existente(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'revisao.csv'
            path.write_text('caso,observacoes_revisor\n0,anotação já feita\n')
            before = path.read_bytes()
            self.assertFalse(salvar_formulario(path, [{'caso': 0, 'observacoes_revisor': ''}]))
            self.assertEqual(path.read_bytes(), before)


if __name__ == '__main__': unittest.main()
