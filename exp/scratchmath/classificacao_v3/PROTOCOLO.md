# Experimento exploratório V3 · regras e árvores de decisão

Definido em 07/12/2026, antes de executar as novas comparações. Não é uma
alteração do pré-registro dos ciclos anteriores nem uma auditoria cega.

## Pergunta

Regex, reconstrução simbólica de erros e uma árvore supervisionada melhoram a
classificação das mesmas 57 folhas reais de equações do primeiro grau já avaliadas?

## Dados e condições fixadas

- Reutilizar `dados/escopo_1grau.jsonl` e as transcrições congeladas de
  `resultados_v2/OCR_qwen25vl_3b.jsonl`. Não chamar nem modificar o leitor.
- Manter as sete categorias originais de `categorias.py`. A causa pedagógica
  não é sinônimo automático de uma operação errada. Não remapear o gabarito.
- Condição principal: sequência ancorada já existente, com enunciado e resposta
  do aluno além da transcrição (28/57 com quebra). Ablação: somente as linhas
  da foto (15/57 com quebra). Isso não mede acerto da linha do erro.
- Reaproveitar previsões anteriores do Qwen 1.5B e 7B somente na condição
  ancorada em que foram obtidas. Não inventar previsões para a ablação pura.

## Métodos, sem busca de hiperparâmetros

1. Regra V2 já salva, como referência histórica.
2. Regex simples de formato (parênteses, transposição, isolamento).
3. Regra simbólica: reconstrução estrutural de troca de sinal, distributiva
   parcial, divisão incorreta e cálculo. Se explicações incompatíveis se
   sobrepõem, abster-se. Não decidir desatenção/compreensão só pela conta.
4. Árvore CART, profundidade máxima 3, folha mínima 3, sem balanceamento.
5. Mesma árvore com `class_weight='balanced'`.
6. Classe majoritária aprendida somente no treino de cada fold, usando a
   mesma porta de entrada dos demais métodos. Mostrar também o chute em todas
   as 57 folhas para explicitar o efeito da cobertura.

## Avaliação fora do treino

Cinco folds por grupo de enunciado normalizado, com embaralhamento e semente
`20261207`. Dentro de cada fold, as árvores só aprendem com folhas elegíveis
do treino; a predição da folha de teste vem de uma árvore que não a viu.
Gravar a partição antes de executar. Não mudar features, parâmetros ou regras
depois de observar o resultado. Os dados já foram explorados no projeto;
esta validação cruzada é exploratória, não um teste externo intocado.

Features permitidas: propriedades das duas linhas da passagem (comprimentos,
operadores, coeficientes, parênteses, equivalência, padrões reconstruídos).
Proibidos nas features: `answer`, `solution`, explicações do dataset, rótulos,
identificadores, previsões dos outros modelos e justificativas geradas por IA.
O enunciado é usado para agrupar, não como feature da árvore.

## Métricas e limites

- Acertos/57, cobertura de classificação e acurácia entre respostas emitidas.
- Acertos entre as mesmas folhas elegíveis, contando abstenção como erro.
- F1 macro nas sete classes, matriz de confusão e suporte por classe.
- Diferença pareada de acurácia contra a regra V2, IC bootstrap por grupo,
  2.000 reamostras, mesma semente. Intervalo cruzando zero não prova ganho.
- Reportar todos os métodos, inclusive se piorarem. Árvores continuam sendo
  aprendizado de máquina; regex e regras simbólicas não aprendem dos rótulos.
- Não usar acurácia no treino ou casos sintéticos como evidência de melhora
  nas folhas reais. Testes unitários verificam somente o funcionamento do código.
- Não medir qualidade da pista, aprendizagem ou fidelidade da transcrição neste
  experimento. Não substituir a pipeline entregue por este protótipo.

## Fontes técnicas consultadas

- [Árvores CART e controle de complexidade](https://scikit-learn.org/stable/modules/tree.html).
- [Validação cruzada e separação entre treino e teste](https://scikit-learn.org/stable/modules/cross_validation.html).
- [Parsing SymPy](https://docs.sympy.org/latest/modules/parsing.html): o parser
  experimental usa AST com operações permitidas, evitando avaliar texto arbitrário.
