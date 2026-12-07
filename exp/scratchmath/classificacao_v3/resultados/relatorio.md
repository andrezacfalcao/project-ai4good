# Resultados V3 · classificacao por regras e arvores

57 folhas reais do ScratchMath; mesmas transcricoes Qwen2.5-VL 3B ja salvas.
Arvores avaliadas fora do treino, em cinco folds fixos por enunciado. Estudo exploratorio.

## ancorado

| Metodo | Acertos/57 | Cobertura | Acerto nos elegiveis | F1 macro (7) | Delta vs regra V2, IC 95% |
| --- | --- | --- | --- | --- | --- |
| regra_v2 | 7/57 (12.3%) | 21/57 | 25.0% | 0.044 | +0.0 pp [+0.0; +0.0] |
| regex | 9/57 (15.8%) | 28/57 | 32.1% | 0.065 | +3.5 pp [-5.3; +14.0] |
| simbolica_estrutural | 8/57 (14.0%) | 15/57 | 28.6% | 0.052 | +1.8 pp [+0.0; +5.3] |
| arvore | 13/57 (22.8%) | 28/57 | 46.4% | 0.114 | +10.5 pp [+0.0; +21.1] |
| arvore_balanceada | 5/57 (8.8%) | 28/57 | 17.9% | 0.069 | -3.5 pp [-14.0; +7.0] |
| majoritaria_mesma_porta | 15/57 (26.3%) | 28/57 | 53.6% | 0.071 | +14.0 pp [+5.3; +22.8] |
| chute_calculo_57 | 32/57 (56.1%) | 57/57 | 53.6% | 0.103 | +43.9 pp [+31.6; +56.1] |
| qwen_1.5b_cache | 5/57 (8.8%) | 28/57 | 17.9% | 0.044 | -3.5 pp [-15.8; +7.0] |
| qwen_7b_cache | 13/57 (22.8%) | 28/57 | 46.4% | 0.066 | +10.5 pp [+0.0; +21.1] |

## puro

| Metodo | Acertos/57 | Cobertura | Acerto nos elegiveis | F1 macro (7) | Delta vs regra V2, IC 95% |
| --- | --- | --- | --- | --- | --- |
| regra_v2 | 1/57 (1.8%) | 7/57 | 6.7% | 0.008 | +0.0 pp [+0.0; +0.0] |
| regex | 2/57 (3.5%) | 15/57 | 13.3% | 0.015 | +1.8 pp [-3.5; +7.1] |
| simbolica_estrutural | 1/57 (1.8%) | 3/57 | 6.7% | 0.008 | +0.0 pp [+0.0; +0.0] |
| arvore | 7/57 (12.3%) | 15/57 | 46.7% | 0.090 | +10.5 pp [+3.5; +19.3] |
| arvore_balanceada | 4/57 (7.0%) | 15/57 | 26.7% | 0.056 | +5.3 pp [-1.8; +12.3] |
| majoritaria_mesma_porta | 5/57 (8.8%) | 15/57 | 33.3% | 0.068 | +7.0 pp [-1.8; +15.8] |
| chute_calculo_57 | 32/57 (56.1%) | 57/57 | 46.7% | 0.103 | +54.4 pp [+42.1; +68.4] |

## Interpretacao e limites

- Nenhum gabarito, solucao ou explicacao do dataset entra nas features. As particoes e hashes estao em `../particoes.json`.
- Ancorado inclui enunciado e resposta do aluno; puro usa so a transcricao. Encontrar quebra nao comprova acertar sua linha.
- Chute em todas as folhas tem cobertura diferente; a linha `majoritaria_mesma_porta` controla essa diferenca.
- Intervalos sao bootstrap exploratorio de predicoes fora do treino; nao incorporam toda a incerteza do treinamento.
- Ha classes com um unico caso e classe ausente. Nao e possivel validar todas as sete causas com este recorte.
- Operacao errada nao identifica sozinha desatencao, desconhecimento ou erro de copia.
- Dados ja explorados no projeto: nao sao teste externo intocado. Sem afinacao apos a leitura desta tabela.
- Nao foram medidas qualidade da pista, seguranca pedagogica ou aprendizagem.
