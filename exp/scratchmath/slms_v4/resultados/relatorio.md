# V4 · resultados locais

57 folhas reais; mesmo contexto nos três modelos; nenhuma nova leitura de imagem.
A categoria verdadeira e a solução do dataset não foram enviadas aos modelos.

## Classificação nas sete categorias

| Modelo | Acertos/57 | F1 macro (7) | JSON válido | Incertos | Média / mediana / p95 (s) |
|---|---:|---:|---:|---:|---:|
| qwen2.5:1.5b | 24/57 (42.1%) | 0.152 | 57/57 | 6 | 5.50 / 4.88 / 8.96 |
| phi4-mini:3.8b | 24/57 (42.1%) | 0.139 | 57/57 | 10 | 11.83 / 9.78 / 19.30 |
| gemma3:4b | 2/57 (3.5%) | 0.014 | 57/57 | 4 | 17.54 / 16.66 / 23.93 |
| sempre_calculo | 32/57 (56.1%) | 0.103 | — | — | — |
| maioria_outros_folds | 32/57 (56.1%) | 0.103 | — | — | — |

## Diferenças pareadas contra Qwen nesta rodada

- phi4-mini:3.8b: +0.0 pontos percentuais; IC exploratório 95% [-15.8; +15.8]; 10 ganhos e 10 perdas.
- gemma3:4b: -38.6 pontos percentuais; IC exploratório 95% [-52.6; -22.8]; 2 ganhos e 24 perdas.

## Pistas: critérios técnicos, não avaliação pedagógica

| Modelo | JSON válido | Passa filtro da plataforma | Pergunta até 40 palavras | Média (s) |
|---|---:|---:|---:|---:|
| qwen2.5:1.5b | 57/57 | 0/57 | 0/57 | 2.77 |
| phi4-mini:3.8b | 57/57 | 22/57 | 37/57 | 6.26 |
| gemma3:4b | 57/57 | 12/57 | 21/57 | 10.78 |

A saída bruta foi avaliada sem substituir por apoio. O filtro não comprova que a pergunta esteja correta, localizada ou pedagogicamente útil.
O formulário `revisao_pistas.csv` tem identificação dos modelos ocultada; campos de avaliação continuam vazios.

## Memória informada pelo Ollama

| Modelo | Maior size observado (GB) | Maior size_vram observado (GB) | Pesos em disco (GB) |
|---|---:|---:|---:|
| qwen2.5:1.5b | 1.11 | 1.11 | 0.99 |
| phi4-mini:3.8b | 2.84 | 2.84 | 2.49 |
| gemma3:4b | 2.79 | 2.79 | 3.35 |

Essas são alocações reportadas pelo serviço, não pico de RAM do sistema. Latências incluem carga quando ocorre; detalhes de geração e carga estão em metricas.json.

## Limitações

Estudo exploratório, sem fine-tuning ou ajuste posterior do prompt. Modelos têm tamanhos diferentes; não atribuir o efeito só à família.
Classes raras e uma ausente; F1 macro de sete classes inclui zero para a classe ausente. Acurácia pode favorecer a categoria majoritária.
O OCR e a tradução permanecem os anteriores e podem estar errados. O subconjunto de 28 com quebra está separado em metricas.json.
Não comparar diretamente com V2/V3: a cobertura e os prompts mudaram. Não houve avaliação de aprendizagem ou piloto com estudantes.
