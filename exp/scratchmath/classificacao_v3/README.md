# Classificação V3 · uma etapa do Atlas do Erro

**Objetivo do produto:** o aluno resolve à mão, envia a foto, confere a
transcrição e recebe pistas da IA para revisar o raciocínio e chegar por si
à resposta. Isso acontece numa plataforma web, com interface React e visão
agregada para o professor. O classificador é uma peça desse fluxo, não o
produto completo nem um substituto da geração de pistas.

Este experimento de **07/12/2026** testa apenas se regex, regras simbólicas
e árvores melhoram o diagnóstico entre duas linhas. Não avalia a qualidade
da pista, a interação web nem a aprendizagem do aluno.

## O que foi feito

Reutilizamos as **57 folhas reais de equações de primeiro grau do ScratchMath**
e as transcrições do Qwen2.5-VL 3B já salvas no Ciclo 2. Não criamos novas
questões nem novos rótulos, não chamamos outro leitor e não rodamos os LLMs
novamente. As previsões Qwen 1.5B e 7B são as registradas anteriormente.

O [protocolo](PROTOCOLO.md), código e [partições](particoes.json) foram
registrados no commit `a877a84` antes de executar esta comparação. As duas
árvores foram treinadas em cinco partições, sempre prevendo cada folha com
um modelo que não recebeu seu rótulo no treino. Não houve busca de parâmetros
nem alteração dos métodos após observar a tabela.

## Resultado principal

Na sequência **ancorada** do Ciclo 2, 28 das 57 folhas chegam à classificação:
o verificador encontra uma quebra usando a transcrição junto com o enunciado
e a resposta final do aluno. Isso não prova que a linha apontada é a correta.

| Método | Acertos nas 57 folhas | Acertos nas mesmas 28 elegíveis |
| --- | --- | --- |
| Regra V2 existente | 7/57 = 12,3% | 7/28 = 25,0% |
| Regex simples de formato | 9/57 = 15,8% | 9/28 = 32,1% |
| Reconstrução simbólica conservadora | 8/57 = 14,0% | 8/28 = 28,6% |
| Árvore, profundidade 3 | 13/57 = 22,8% | 13/28 = 46,4% |
| Árvore com balanceamento | 5/57 = 8,8% | 5/28 = 17,9% |
| Categoria majoritária do treino, mesma porta | 15/57 = 26,3% | 15/28 = 53,6% |
| Qwen 1.5B, cache anterior | 5/57 = 8,8% | 5/28 = 17,9% |
| Qwen 7B, cache anterior | 13/57 = 22,8% | 13/28 = 46,4% |

Abstenções contam como erro nesses denominadores. A regra V2 só emite 21
categorias e a simbólica conservadora, 15. Não eliminamos essas abstenções
para melhorar artificialmente a acurácia da comparação.

Responder sempre `erro_calculo` nas **57 folhas**, sem a limitação do SymPy,
acerta 32/57 = 56,1%. É outra condição de cobertura e está separada no relatório.

**Houve aumento em relação à regra antiga**, mas a árvore ainda não ganhou
da categoria mais frequente nas mesmas 28 folhas. O ganho da árvore contra
a regra V2 foi de 10,5 pontos percentuais; o intervalo exploratório de 95%
vai de 0 a 21,1 pontos. Não é evidência confirmatória de superioridade.

O F1 macro nas sete classes foi de 0,044 para a regra V2, 0,114 para a árvore
e 0,071 para a maioria com a mesma porta: a árvore reconhece mais diversidade
de classes, mesmo sem vencer em acurácia. Ela acertou nove erros de cálculo
e quatro de atenção, mas esses poucos acertos não validam inferência da causa.
Balancear as classes espalhou as respostas e reduziu os acertos; não adotar
esse ajuste apenas porque parece adequado em princípio.

## Ablação: somente o que veio da foto

Sem as âncoras do enunciado e da resposta final, só 15/57 folhas têm uma
quebra detectada. A árvore acertou 7/57 e a regra V2, 1/57. A maioria aprendida
nos respectivos treinos acertou 5/57. O resultado é exploratório, com poucas
folhas e classes raras; a cobertura visual continua sendo um gargalo.

Não usamos as previsões anteriores dos Qwens nessa condição porque elas
receberam uma entrada diferente. Veja os números completos no
[relatório](resultados/relatorio.md).

## O que isso significa para as pistas da IA

- Regex é útil para reconhecer formato, limpar a transcrição e levantar
  hipóteses; sozinha não demonstra que a operação matemática esteja errada.
- A regra simbólica tenta reconstruir uma transformação incorreta e fornecer
  evidência verificável, como um termo movido com o sinal preservado. Quando
  mais de uma hipótese cabe, ela se abstém.
- A árvore é aprendizado de máquina supervisionado. Precisa de exemplos
  rotulados e avaliação fora do treino; não é uma lista fixa de regras.
- Uma operação observável pode ter causas distintas: o mesmo sinal errado
  pode ser descuido, erro de cópia ou desconhecimento. As sete categorias do
  ScratchMath incluem essas causas; não mudamos seus rótulos para obter ganho.
- A IA pode usar as evidências da regra para formular uma pergunta orientadora
  e escolher a próxima pista. **Este experimento não testou essa geração** e
  não autoriza retirar a IA da etapa de ajuda ao aluno nem afirmar que ela já
  formula pistas corretas e seguras.

O próximo teste de pistas deve medir orientação correta e localizada,
ausência de resposta/passagem corrigida, tratamento da incerteza e se a nova
tentativa do aluno progride. Acertar o nome do erro não é suficiente.

## Como reproduzir

Na raiz do repositório, com as dependências de [requirements.txt](requirements.txt):

```bash
.venv/bin/python -m unittest discover -s exp/scratchmath/classificacao_v3 -p 'test_*.py' -v
.venv/bin/python exp/scratchmath/classificacao_v3/avaliar.py
```

As partições já estão congeladas. `preparar.py` recusa sobrescrevê-las.
O executor verifica os hashes das fontes e grava os resultados somente em
`classificacao_v3/resultados/`. Não precisa de Ollama nem de baixar pesos.

Há onze testes de comportamento do parser e das regras. Eles não são a
amostra de avaliação de acurácia. O parser experimental aceita uma gramática
aritmética restrita via AST e rejeita chamadas, atributos e símbolos extras.

## Evidências e limitações

- [Métricas e matrizes de confusão](resultados/metricas.json).
- [Previsões por folha, ancoradas](resultados/ancorado_predicoes.json).
- [Previsões por folha, só a foto](resultados/puro_predicoes.json).
- [Índices de treino/teste de cada árvore](resultados/ancorado_treinos.json).
- Arquivos `*_fold*.txt` em `resultados/` mostram as regras aprendidas em
  cada treino, sem treinar uma árvore final nos dados de teste.

Todas as folhas já foram exploradas em ciclos anteriores do projeto: os
folds impedem o uso do rótulo da própria folha no treino, mas não transformam
o conjunto em teste externo intocado. Há apenas um caso de raciocínio e
nenhum de compreensão no recorte; não há base para validar as sete classes.
Os intervalos não incorporam toda a incerteza do treinamento. Não afinamos
parâmetros para vencer esta tabela nem alteramos a pipeline original.

Fontes oficiais dos métodos e desenho de avaliação: [CART no scikit-learn](https://scikit-learn.org/stable/modules/tree.html),
[validação cruzada](https://scikit-learn.org/stable/modules/cross_validation.html)
e [parsing do SymPy](https://docs.sympy.org/latest/modules/parsing.html).
