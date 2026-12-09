# V4 · comparação local de SLMs

Protocolo exploratório definido em 08/12/2026, antes das inferências desta rodada.
Autorização: executar Phi-4-mini e Gemma 3 4B contra Qwen2.5 1.5B nas mesmas
amostras reais do ScratchMath. Não é auditoria independente nem teste externo
intocado: o projeto já explorou esses dados.

## Hipótese e escopo

Comparar `qwen2.5:1.5b`, `phi4-mini:3.8b` e `gemma3:4b` em classificação das
sete categorias originais e geração de uma primeira pergunta orientadora.
Não treinar ou ajustar os modelos; não alterar o aplicativo nesta rodada.
Modelos têm tamanhos diferentes: eventual ganho também pode decorrer de mais
parâmetros e custo computacional, não apenas da família do modelo.

## Entradas e prevenção de vazamento

- As mesmas 57 amostras de `../dados/escopo_1grau.jsonl`.
- Enunciado em português de `../dados/middle_pt.jsonl`, resposta final DO ALUNO,
  linhas OCR e sequência ancorada de `../resultados_v2/OCR_qwen25vl_3b.jsonl`.
- A sequência ancorada contém enunciado e resposta do aluno além das linhas
  reconhecidas; não afirmar que tudo foi lido da foto.
- Da análise SymPy em cache, somente estado, número da passagem e texto da
  passagem. Não enviar categorias sugeridas pelas regras antigas.
- Nunca enviar `answer`, `solution`, `solution_pt`, categoria verdadeira ou
  explicação do dataset ao modelo. Categorias globais e suas definições são
  permitidas; o rótulo de cada amostra fica em arquivo de avaliação separado.
- Exportar lista permitida para `entradas/casos.jsonl`; congelar arquivos-fonte,
  prompts, filtro e configurações por SHA-256 em `manifesto.json`.
- Todos os modelos recebem o mesmo contexto. Não eliminar amostras quando o
  SymPy não encontrar quebra: a condição principal usa todas as 57. Reportar
  também o subconjunto fixo de 28 com quebra ancorada, apenas como análise secundária.

## Tarefas independentes

1. **Classificação:** saída JSON com `categoria_erro` (um dos sete códigos),
   `evidencia` curta e `incerto` booleano. Nenhum exemplo rotulado ou fine-tuning.
   Respostas inválidas ou falhas contam como erro e ficam registradas.
2. **Pista:** uma pergunta em português, até 40 palavras, sem resolver ou corrigir
   a conta. Entrada idêntica nos três modelos e independente da categoria que
   cada um previu. Saída JSON com `pista`; não aplicar pergunta substituta no
   experimento, pois esconderia a qualidade real do modelo.

Os modelos são chamados em sequência, um por vez, na ordem Qwen, Phi, Gemma;
57 classificações e 57 pistas por modelo (342 chamadas medidas no total).
Não ajustar prompts, parâmetros ou categorias depois de observar resultados.

## Configuração fixa e registro

Ollama local, quantizações distribuídas pelas tags; registrar digest, tamanho,
quantização e versão do serviço antes de iniciar cada modelo. Mesmos parâmetros:
`temperature=0`, `seed=20261208`, `num_ctx=4096`, `num_predict=384`, JSON Schema,
`stream=false`, `keep_alive=2m`. Timeout de 180 segundos, sem reparo de JSON e sem
nova tentativa automática. Erros técnicos permanecem no denominador.

Não fazer aquecimento sintético. Reportar latência total e duração de carregamento
separadas; a primeira chamada pode incluir carga fria. Registrar contagem de
tokens e tempos fornecidos pelo Ollama. Consultar `/api/ps` após cada chamada:
`size` e `size_vram` são alocações informadas pelo serviço, não pico de RAM do
computador nem medição independente de memória. Descarregar cada modelo ao final.
Não executar os três simultaneamente. O servidor web local pode continuar aberto;
atividade concorrente do computador limita a interpretação dos tempos.

## Métricas e interpretação

- Acurácia/57, F1 macro nas sete classes (incluindo classe ausente como zero),
  métricas por classe, matriz de confusão, distribuição prevista, JSON válido e
  cobertura. Mostrar também F1 somente das classes presentes, identificado.
- Baseline predefinida `erro_calculo` em todas as amostras; baseline de maioria
  aprendida nos outros folds do particionamento V3, sem usar o rótulo da amostra.
- Diferenças pareadas entre novos SLMs e Qwen com IC bootstrap de 95%, 2.000
  reamostras por grupo de enunciado, semente fixa. Não tratar incerteza como vitória.
- Latência média/mediana/p95, duração média de carga e geração, tokens por segundo
  e máxima alocação observada do modelo no Ollama. Pesos em disco não são RAM.
- Para pistas: validade do JSON, pergunta curta, aplicação do filtro atual da
  plataforma e violações explícitas. Aprovação do filtro não comprova correção
  pedagógica ou ausência de vazamento semântico. Registrar bruto e criar planilha
  de revisão com identidade dos modelos ocultada; avaliação pedagógica permanece
  pendente até revisão própria, sem inventar notas de professor.
- Reportar separadamente as duas tarefas. Não escolher automaticamente o mesmo
  modelo para ambas. Não comparar diretamente os números novos aos caches V2/V3
  como efeito causal de troca de modelo, pois prompts e cobertura diferem.
- As 57 amostras têm classes raras e uma categoria ausente. Não generalizar a
  conclusão a todos os erros, a outras faixas escolares ou à aprendizagem.

## Alternativas pesquisadas antes da execução

| Modelo | Fonte oficial | Estado antes da rodada |
|---|---|---|
| Qwen2.5 1.5B | https://ollama.com/library/qwen2.5:1.5b | Instalado e utilizado no projeto; referência a reexecutar |
| Phi-4-mini 3.8B | https://huggingface.co/microsoft/Phi-4-mini-instruct ; https://ollama.com/library/phi4-mini | Consultado; selecionado para execução |
| Gemma 3 4B | https://huggingface.co/google/gemma-3-4b-it ; https://ollama.com/library/gemma3:4b | Consultado; selecionado para execução |
| SmolLM3 3B | https://huggingface.co/HuggingFaceTB/SmolLM3-3B | Somente consultado; fora desta rodada autorizada |

Phi destaca matemática/lógica e português; SmolLM3 declara português entre os
idiomas nativos; Gemma 3 declara suporte multilíngue. Essas descrições motivam
testes e não demonstram superioridade no ScratchMath. Gemma 2 2B dos experimentos
anteriores é outro modelo, cujos resultados não são atribuídos ao Gemma 3 4B.
