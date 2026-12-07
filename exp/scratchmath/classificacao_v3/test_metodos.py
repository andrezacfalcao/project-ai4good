"""Testes de comportamento do protótipo; não medem acurácia no ScratchMath."""
import unittest

import metodos


class RegrasTest(unittest.TestCase):
    def test_troca_sinal_reconstruida(self):
        self.assertEqual(metodos.simbolica("2x+4=10", "2x=14")["tipo"], "troca_sinal")

    def test_distributiva_preservada(self):
        self.assertEqual(metodos.simbolica("3(x+4)=21", "3x+4=21")["tipo"], "distributiva")

    def test_conta_errada(self):
        self.assertEqual(metodos.simbolica("x=10-4", "x=7")["tipo"], "conta")

    def test_passagem_correta_nao_recebe_tipo_erro(self):
        self.assertEqual(metodos.simbolica("2x+4=10", "2x=6")["tipo"], "sem_erro")

    def test_equacao_invalida_abstem(self):
        self.assertIsNone(metodos.simbolica("4X+8-20", "***")["categoria"])

    def test_parser_rejeita_chamada(self):
        self.assertIsNone(metodos.equacao("__import__('os')=1"))

    def test_parser_rejeita_atributo(self):
        self.assertIsNone(metodos.equacao("x.__class__=1"))

    def test_parser_latex_fracao(self):
        self.assertIsNotNone(metodos.equacao(r"\frac{2x}{3}=4"))

    def test_simbolos_extra_rejeitados(self):
        self.assertIsNone(metodos.equacao("2x+S=10"))

    def test_reordenacao_nao_e_erro(self):
        self.assertEqual(metodos.simbolica("2x+4=10", "10=4+2x")["tipo"], "sem_erro")

    def test_features_nao_aceitam_rotulo_ou_gabarito(self):
        f = metodos.features("2x+4=10", "2x=14")
        self.assertTrue(all(isinstance(v, (int, float)) for v in f.values()))
        self.assertFalse(any(k in f for k in ("gt_codigo", "answer", "solution", "question_id")))


if __name__ == "__main__":
    unittest.main()
