# V4 · Phi-4-mini, Gemma 3 4B e Qwen2.5 1.5B

Comparação local autorizada para a Math Trace, separada do aplicativo e dos
experimentos anteriores. Protocolo e entradas congelados no commit `3c13e2e`,
antes das inferências medidas. Nesta rodada, não há fine-tuning nem nova leitura
de imagem: os três modelos recebem os mesmos textos e evidências em cache.

**Estado:** execução concluída. Foram registradas 342 respostas JSON válidas,
sem falhas HTTP; entradas, pedidos e digests conferidos. Computador: Apple M3,
16 GiB de RAM, Ollama 0.32.1. Nenhuma alternativa melhorou a classificação
em relação ao Qwen nesta configuração.

## Resultado medido

| Modelo | Acertos/57 | Acurácia | F1 macro nas 7 classes | Tempo médio de classificação |
|---|---:|---:|---:|---:|
| Qwen2.5 1.5B | 24 | 42,1% | 0,152 | 5,50 s |
| Phi-4-mini 3.8B | 24 | 42,1% | 0,139 | 11,83 s |
| Gemma 3 4B | 2 | 3,5% | 0,014 | 17,54 s |
| Sempre responder `erro_calculo` | 32 | 56,1% | 0,103 | — |

O Phi empatou em acurácia e teve F1 menor e maior latência. Houve dez casos em
que acertou e o Qwen errou, e dez no sentido contrário; o IC exploratório da
diferença inclui tanto ganho quanto perda. O Gemma previu `erro_raciocinio` em
46 casos, embora só um tenha esse rótulo verdadeiro. Isso descreve o colapso
observado das previsões; não estabelece sua causa nem a capacidade geral do modelo.

Responder sempre a classe mais frequente supera todos em acurácia. Qwen e Phi
têm F1 macro maior que essa referência, mas reconhecem apenas três categorias
nas previsões. Nenhum resultado demonstra classificação confiável das sete
causas. Não adotar um modelo maior apenas pelo tamanho ou pelos benchmarks
gerais de matemática do fabricante.

No subconjunto secundário de 28 casos com quebra anterior, os acertos foram
13 para Qwen, 12 para Phi e 1 para Gemma. Esses números novos usam o mesmo
contexto V4; não são reapresentação dos caches V2/V3.

| Modelo | Pergunta de até 40 palavras | Aceita pelo filtro atual | Tempo médio de geração |
|---|---:|---:|---:|
| Qwen2.5 1.5B | 0/57 | 0/57 | 2,77 s |
| Phi-4-mini 3.8B | 37/57 | 22/57 | 6,26 s |
| Gemma 3 4B | 21/57 | 12/57 | 10,78 s |

O Phi apresentou maior adesão ao formato solicitado para pistas. **Não se pode
concluir que suas pistas ensinam melhor.** O Qwen produziu instruções em vez de
perguntas nesta configuração; uma instrução pode ser útil e ainda assim falhar
no formato exigido. O filtro também pode recusar perguntas aceitáveis: ele é
conservador com numerais, menção ao valor da incógnita e outros padrões.
As saídas não foram substituídas por apoio pronto para melhorar os números.
Os prompts V4 diferem do prompt atual do aplicativo: esses índices não são
medição direta da qualidade das pistas em produção.

As maiores alocações informadas pelo Ollama foram 1,11 GB (Qwen), 2,84 GB (Phi)
e 2,79 GB (Gemma). Não são pico de RAM do sistema. Houve variação de carga e
geração no Phi; os tempos brutos e internos foram preservados, sem descartar
as chamadas mais lentas.

**Decisão nesta rodada:** manter Qwen como referência experimental de
classificação; não substituir o modelo do aplicativo. Phi é um candidato para
revisão posterior das pistas, pelo cumprimento de formato, não um vencedor
pedagógico validado. Antes de outro ensaio, revisar o escopo e a fidelidade das
entradas; preservar as sete categorias e reservar avaliação separada para
eventuais ajustes de prompt. Nenhum ajuste desse tipo foi executado nesta rodada.

Arquivos de evidência:

- [Relatório completo](resultados/relatorio.md), [métricas por classe e matrizes](resultados/metricas.json).
- [Predições pareadas com referência](resultados/predicoes_pareadas.json).
- [Verificação das 342 chamadas](resultados/verificacao.json), [ambiente](resultados/ambiente.json) e [pesos/quantizações/digests](resultados/modelos.json).
- [Formulário de revisão de pistas](resultados/revisao_pistas.csv) e [guia de anotação](resultados/GUIA_REVISAO_PISTAS.md).
- [Saída dos testes](resultados/testes.txt) e [log de execução](resultados/execucao.log).

Os campos de avaliação pedagógica do CSV continuam vazios. Não houve piloto
com estudantes, auditoria cega independente nem evidência nova de aprendizagem.

## O que está sendo comparado

Cada modelo faz 57 classificações nas sete categorias oficiais do ScratchMath e
gera 57 primeiras perguntas orientadoras, totalizando 342 chamadas medidas.
A entrada das pistas não depende da classificação que cada modelo produziu:
assim, a comparação de geração recebe o mesmo contexto nos três modelos.

Modelos: `qwen2.5:1.5b`, `phi4-mini:3.8b` e `gemma3:4b`. As descrições oficiais,
as decisões e os parâmetros estão no [protocolo](PROTOCOLO.md). SmolLM3 foi
somente consultado; Gemma 2 2B de rodadas anteriores não é Gemma 3 4B.

## Entradas e rótulos

Fonte dos dados: [ScratchMath, Song et al.](https://huggingface.co/datasets/songdj/ScratchMath),
subset `middle`, licença declarada CC-BY-NC-SA-4.0. As entradas desta rodada são
derivadas do recorte, da tradução e das transcrições anteriores do projeto;
nenhuma nova foto foi processada. Preservar essa atribuição ao reutilizar os dados.

- [`entradas/casos.jsonl`](entradas/casos.jsonl): somente enunciado traduzido,
  linhas OCR, sequência ancorada, resposta do aluno e estado/passagem do SymPy.
- [`entradas/rotulos.jsonl`](entradas/rotulos.jsonl): categoria correta e grupos
  de avaliação; esse arquivo não é enviado aos modelos.
- [`entradas/config.json`](entradas/config.json): prompts, parâmetros e schemas.
- [`manifesto.json`](manifesto.json): hashes de dados, código e filtro congelados.

`answer`, `solution`, explicações do dataset e categoria verdadeira não entram
nos pedidos de inferência. A sequência ancorada inclui dados do enunciado e da
resposta DO ALUNO; não é somente o conteúdo lido da foto e não é gabarito.

**Limitação observada na inspeção dos enunciados:** o arquivo histórico
`escopo_1grau.jsonl` foi selecionado por heurística e contém questões fora do
recorte estrito de equações do primeiro grau, incluindo fatoração e radicais.
Por exemplo, os índices 17, 70 e 149 contêm, respectivamente, transformação de
uma equação quadrática, expressão com radicais e fatoração. Há enunciados com
mistura de português, inglês e chinês na tradução em cache. Nada disso foi
corrigido ou excluído durante a comparação; os mesmos 57 casos foram mantidos.
Essas limitações afetam a interpretação e impedem chamar o conjunto de um
benchmark limpo de 57 equações lineares.

## Reproduzir e retomar

Na raiz do repositório, criar o ambiente próprio da rodada e instalar modelos:

```bash
python3 -m venv exp/scratchmath/slms_v4/.venv
exp/scratchmath/slms_v4/.venv/bin/python -m pip install -r exp/scratchmath/slms_v4/requirements-lock.txt
ollama pull qwen2.5:1.5b
ollama pull phi4-mini:3.8b
ollama pull gemma3:4b
exp/scratchmath/slms_v4/.venv/bin/python exp/scratchmath/slms_v4/experimento.py verificar
exp/scratchmath/slms_v4/.venv/bin/python exp/scratchmath/slms_v4/experimento.py rodar
exp/scratchmath/slms_v4/.venv/bin/python exp/scratchmath/slms_v4/avaliar.py
exp/scratchmath/slms_v4/.venv/bin/python exp/scratchmath/slms_v4/verificar_resultados.py
```

O manifesto já foi gerado; `preparar` não deve ser executado para sobrescrevê-lo.
O executor retoma somente registros compatíveis com o protocolo, entrada e digest
do modelo. Se as tags do Ollama mudarem, o cache anterior não é aceito como se
fosse a mesma execução. Os digests originais ficam no registro de modelos.
Reavaliar não sobrescreve o formulário de pistas existente, preservando anotações.

Testes dos contratos e regressões:

```bash
exp/scratchmath/slms_v4/.venv/bin/python -m unittest discover -s exp/scratchmath/slms_v4/testes -v
```

Oito testes passaram antes da execução: isolamento dos campos, contratos de
saída, cache incompatível/duplicado, denominadores, pareamento, telemetria
malformada e preservação do formulário. Testes de software não medem qualidade
dos modelos. As três falhas encontradas na revisão foram reproduzidas antes
das correções; não houve retuning de prompt após observar previsões.

## Como interpretar

Acurácia e F1 avaliam o rótulo original do dataset, sem recategorizar exemplos.
São mostrados baselines de maioria e os resultados das classes raras. Respostas
inválidas e falhas técnicas ficam no denominador. O subconjunto de 28 casos com
quebra algébrica anterior é secundário, não substitui o resultado nas 57 amostras.

Nas pistas, passar pelo filtro significa cumprir alguns critérios programados;
não demonstra orientação correta, localizada ou que promove aprendizagem.
A revisão pedagógica tem campos separados e não pode ser substituída por uma
porcentagem de aprovação do filtro. Os resultados desta rodada não devem ser
comparados diretamente aos caches V2/V3 como efeito causal de trocar o modelo:
mudaram os prompts e a cobertura. O Qwen foi reexecutado como referência justa.

Memória é a alocação informada pelo Ollama, não pico independente de RAM; os
tempos foram medidos neste computador e incluem carga quando ocorre. Os modelos
têm tamanhos diferentes, o que também pode explicar diferenças de desempenho.
Nenhum modelo é integrado automaticamente à plataforma a partir desta rodada.
