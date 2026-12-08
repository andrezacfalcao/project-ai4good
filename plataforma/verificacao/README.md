# Execução local · 7 de dezembro de 2026

Esta é uma verificação do protótipo, não um novo benchmark nem um teste com alunos.

| Verificação | Resultado observado |
|---|---|
| API integrada | 17 testes passaram, banco temporário e modelo substituto |
| Frontend | TypeScript e build Vite concluídos |
| Identidade | Logo original da Math Trace, roxo, lavanda e azul-marinho |
| Exemplo | Foto original ScratchMath 000; igualdade das linhas com `seq_ancorada` do Ciclo 2 e hash da foto verificados por teste |
| Fluxo no navegador | Conferência → passagem 4 localizada → pergunta de apoio → correção digitada pelo operador → conclusão reconhecida |
| Histórico | Tentativas persistidas e resolução concluída exibidas |
| Visão agregada | Uma contribuição de QA autorizada, categoria operacional, sem linhas ou nomes na visão do professor |
| Responsividade | Layout observado em 1440×1000 e 390×844; documento com 390 px de largura no teste móvel, sem transbordamento horizontal |
| Modelos | Qwen2.5-VL 3B e Qwen2.5 1.5B disponíveis no Ollama local |

## Inferência real de imagem

[`leitura-real.json`](leitura-real.json) registra o POST real a `/api/transcribe`,
com a foto ScratchMath 000, retorno HTTP 200 em aproximadamente 63 segundos.
O modelo produziu duas linhas legíveis e uma terceira linha inconsistente com a
foto, contendo mais de uma igualdade. O parser pede revisão para essa linha.
Não é uma leitura perfeita e o resultado não foi trocado pelo registro anterior.
O prompt desta chamada é o do protótipo, não uma reprodução exata do prompt do
Ciclo 2; os resultados não devem ser comparados como nova medição de acurácia.

O botão de exemplo usa **a leitura anterior registrada**, acrescida do enunciado
e da resposta do aluno conforme a condição ancorada. A distinção aparece na tela.

## Inferência real de pergunta

No navegador, a primeira geração foi recusada (`support_reason=filtered`).
A interface mostrou a pergunta de apoio:
“Qual operação está ligando a incógnita ao coeficiente nessa linha?”.

[`pista-real.json`](pista-real.json) registra uma chamada diagnóstica adicional,
com somente as linhas do aluno e a análise operacional. O modelo mencionou
uma passagem para uma linha inexistente e usou algarismos; a saída foi rejeitada.
Não apresentamos esse resultado como qualidade pedagógica validada ou geração
livre confiável. O filtro e a substituição funcionaram nesse caso observado.

## Evidências

- [`testes-api.txt`](testes-api.txt): saída completa da suíte. Há um aviso de
  depreciação do adaptador TestClient/httpx, sem falhas; não foi ocultado.
- [`build-react.txt`](build-react.txt): compilação do frontend.
- [`scratchmath-conferencia.jpg`](scratchmath-conferencia.jpg): identidade e foto
  real do dataset, com origem explícita das linhas.
- [`scratchmath-pista.jpg`](scratchmath-pista.jpg): análise e apoio identificado.
- [`mobile-390.jpg`](mobile-390.jpg): conferência no layout móvel.

A resolução corrigida foi digitada pelo operador durante QA; não foi fornecida
pela IA. Uma sessão sintética criada no QA anterior foi retirada do banco local
após backup em `/tmp`; a interface e o histórico de demonstração passaram a usar
o ScratchMath. O banco, os modelos e as dependências instaladas não entram no Git.

## Revisão de código e regressões

Foram reproduzidos e corrigidos três casos adicionais: resposta explícita com
“um” por extenso, cancelamento de denominador com incógnita que apagava restrição
de domínio e bloqueio da correção de uma primeira linha sem solução única.
Os testes desses três casos falharam antes dos ajustes e passaram depois.
O filtro admite um/uma como artigo somente em contextos pedagógicos delimitados;
isso não elimina a necessidade de avaliar semanticamente as pistas.
A exclusão da sessão ativa também volta o caderno à etapa inicial.
