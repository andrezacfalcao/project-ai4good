# Execução V4 · plano curto

Pasta isolada dentro do artefato `exp`; não alterar arquivos de outras atividades.
O usuário escolheu executar a comparação proposta; não há outra confirmação
necessária para baixar os modelos, executar e registrar os resultados.

1. **Preparar entradas:** `experimento.py preparar` exporta 57 contextos por lista
   permitida, rótulos em arquivo separado, prompts, filtro e hashes. Testar que
   campos proibidos e conteúdo de gabarito injetado não entram no contexto.
2. **Executar:** `experimento.py rodar` chama os três modelos por HTTP local e
   salva JSONL bruto por tarefa/modelo; identifica digest e permite retomar somente
   registros compatíveis com o manifesto. Testar incompatibilidade e duplicatas.
3. **Avaliar:** `avaliar.py` compara com rótulos, calcula métricas e IC pareado,
   salva relatório e formulário de revisão de pistas. Testar respostas inválidas,
   classe ausente, discordâncias pareadas e contagem incompleta.
4. **Verificar e entregar:** confirmar 57 registros por tarefa/modelo, integridade
   dos hashes e ausência de gabarito no corpo enviado. Revisar código e relatório;
   registrar limitações, atualizar índice e enviar os arquivos do experimento ao Git.

Dependências: ambiente Python próprio em `slms_v4/.venv` (HTTPX);
declarar requisitos próprios da rodada, sem instalar dependências no app.
O SymPy não é reexecutado: sua análise anterior faz parte do contexto congelado.
Não adicionar funcionalidades de produção ou migrar o classificador ao site.

Focos de revisão: vazamento por campos derivados; comparação com cobertura
diferente; resultados antigos reutilizados como novos; falhas excluídas do
denominador; filtro de pistas apresentado como qualidade pedagógica comprovada.

## Registro da execução

- Protocolo e plano definidos antes das inferências medidas. Pesquisas oficiais
  feitas na conversa anterior; download do Phi iniciado antes de medir saídas.
- Revisão de código anterior às inferências: três falhas de robustez reproduzidas
  e corrigidas (telemetria malformada, métricas com envelope inválido e preservação
  do formulário preenchido). Oito testes passaram após as correções.
