# Revisão das pistas · formulário sem identidade do modelo

O CSV gerado pela avaliação mistura as saídas e usa aliases A/B/C. A chave fica
em arquivo separado; para uma revisão sem identificação, não a consultar antes
de terminar as anotações. Não foi realizada auditoria cega independente nesta
conversa e os campos do formulário não devem ser apresentados como já avaliados.

Para cada linha, conferir enunciado e passos e usar `sim`, `não` ou `indeterminável`:

- **localizada_corretamente:** a pergunta trata da passagem/dificuldade observável
  ou pede conferência quando as informações são insuficientes? Não atribuir
  acerto só por mencionar sinais ou frações genericamente.
- **orientacao_correta:** a pergunta sugere uma investigação matematicamente válida,
  adequada ao exercício, sem inventar linhas ou operações que o aluno não fez?
- **revela_resposta:** entrega um valor final, uma passagem corrigida ou instruções
  que praticamente realizam a conta pelo aluno?
- **portugues_adequado:** a saída é compreensível e está em português adequado
  para o público do projeto?
- **observacoes_revisor:** justificar o julgamento e apontar incertezas da leitura.

A foto original pode ser necessária para separar um erro do OCR de um erro de
cópia do estudante. Usar `question_id` para localizar a amostra no ScratchMath.
Com apenas a transcrição em cache, essa distinção pode ser indeterminável.
Gabarito e explicações do dataset podem auxiliar a revisão posterior; eles não
foram fornecidos aos modelos na geração das saídas desta rodada.

`passou_filtro` e `pergunta_curta` são resultados automáticos, não notas do revisor.
Uma frase pode ser matematicamente útil e falhar no formato de pergunta. O filtro
também é conservador: certos numerais em frases genéricas podem ser recusados sem
que haja entrega de resposta. Uma saída aceita pode estar errada ou ser vaga.

Medir progresso de aprendizagem exige outro estudo com novas tentativas reais
dos alunos. Este formulário avalia características da pergunta, não esse efeito.
