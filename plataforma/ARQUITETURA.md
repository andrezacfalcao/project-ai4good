# Math Trace · arquitetura técnica

Documentação do código disponível em `plataforma/`, revisada em 08/12/2026.
Descreve o protótipo executado e identifica separadamente as partes pendentes.
Não substitui a folha de autoria da aluna nem uma auditoria independente.

## Objetivo e estado da implementação

A Math Trace é uma plataforma web de apoio ao estudo de Matemática. Seu objetivo
é analisar tentativas de resolução, localizar passagens incorretas, classificar
erros e oferecer pistas para que o aluno revise o raciocínio e tente novamente.

O protótipo já integra foto, transcrição, conferência humana, verificação
algébrica, hipóteses operacionais, perguntas orientadoras, novas tentativas,
histórico e contagens agregadas. O recorte é de equações do primeiro grau em `x`
com solução única e expressões aceitas pelo parser.

A saída final de classificação pretendida é uma das **sete categorias do
ScratchMath**, definidas em [`categorias.py`](../exp/scratchmath/categorias.py).
Essa classificação ainda não está integrada como um módulo final validado na
plataforma. As etiquetas exibidas hoje, como mudança de sinal e isolamento da
incógnita, são hipóteses operacionais do código matemático. Não representam uma
implementação completa do classificador de sete categorias.

## Componentes e tecnologias

| Camada | Tecnologia e versão registrada | Responsabilidade |
|---|---|---|
| Interface | React/React DOM 19.3.1 | Telas, edição de linhas, pistas, tentativas, histórico e mapa |
| Tipagem | TypeScript 5.9.3, modo estrito | Contratos de dados e checagem do frontend na compilação |
| Desenvolvimento e build | Vite 7.3.8, plugin React 5.2.0, npm | Compilar a interface e encaminhar `/api` ao backend durante desenvolvimento |
| Apresentação | CSS responsivo, Lucide React 0.468.0 | Paleta da Math Trace, adaptação de layout e ícones |
| API | Python, FastAPI 0.165.2, Pydantic 2.14.4 | Rotas HTTP, validação e coordenação das etapas |
| Servidor | Uvicorn 0.56.0 | Executar a aplicação ASGI em `127.0.0.1:8000` |
| Upload e imagem | python-multipart 0.0.34, Pillow 12.3.0 | Receber o arquivo e verificar formato, integridade e dimensões |
| Inferência local | Ollama | Disponibilizar os modelos por HTTP em `127.0.0.1:11434` |
| Leitura visual | Qwen2.5-VL 3B, identificador `qwen2.5vl:3b` | Transcrever as igualdades visíveis na foto |
| Perguntas orientadoras | Qwen2.5 1.5B, identificador `qwen2.5:1.5b` | Formular perguntas a partir das linhas e da análise |
| Cliente dos modelos | HTTPX 0.29.0 | Fazer chamadas HTTP assíncronas ao Ollama |
| Verificação matemática | SymPy 1.14.0, `ast`, `re` e regras próprias | Interpretar expressões, comparar igualdades e levantar hipóteses |
| Persistência | SQLite via biblioteca padrão `sqlite3` | Guardar sessões, tentativas, pistas e consentimento |
| Verificação de software | unittest, FastAPI TestClient, banco temporário | Exercitar contratos e regressões da API |

Versões completas: [`package-lock.json`](frontend/package-lock.json) e
[`requirements-lock.txt`](requirements-lock.txt). A versão de Python registrada
na execução dos testes foi 3.14. A interface usa DM Sans e Manrope via Google
Fonts, com fontes do sistema como alternativa. As fontes são uma requisição
externa da interface; não recebem a foto ou as linhas de resolução pelo código.

## Organização e comunicação

O navegador executa a interface. O backend e o Ollama executam no computador
local. Esse protótipo não executa os modelos dentro do navegador nem demonstra
inferência no celular. Na versão compilada, o próprio FastAPI entrega os arquivos
estáticos do React, mantendo página e API na mesma origem.

```mermaid
flowchart LR
    subgraph NAVEGADOR["Navegador"]
        UI["React + TypeScript"]
    end
    subgraph COMPUTADOR["Computador local"]
        API["FastAPI + Uvicorn"]
        IMG["Validação de imagem"]
        MATH["Parser + SymPy + regras"]
        FILTER["Filtro de pistas e apoio"]
        OLLAMA["Ollama"]
        VISION["Qwen2.5-VL 3B"]
        TEXT["Qwen2.5 1.5B"]
        DB[("SQLite")]
    end
    UI <-->|"HTTP: JSON ou upload multipart"| API
    API --> IMG
    API <--> MATH
    API <--> FILTER
    API <-->|"HTTP local"| OLLAMA
    OLLAMA <--> VISION
    OLLAMA <--> TEXT
    API <--> DB
```

O backend coordena as chamadas por funções Python. Há um bloqueio assíncrono
por sessão nas operações de alteração, para evitar pedidos simultâneos de pista
ou tentativa sobre o mesmo estado. Não há fila de tarefas ou orquestrador de
agentes nesta versão.

## Caminho de uma resolução

1. **Entrada.** O aluno escolhe uma foto ou digita os passos. A API aceita imagens
   JPG, PNG ou WebP de até 8 MB e 20 megapixels. As linhas confirmadas devem ter
   entre 2 e 20 itens, com no máximo 300 caracteres por linha.
2. **Transcrição.** A API codifica a imagem em Base64 e chama `/api/chat` do
   Ollama com o Qwen visual. O prompt pede uma transcrição literal, preservando
   os erros, e uma saída JSON com a lista `linhas`. Essa instrução não garante
   fidelidade: a saída pode conter erros de leitura ou passos inventados.
3. **Conferência humana.** A interface mostra a foto e campos editáveis. O aluno
   confere os símbolos e inclui a equação do enunciado como primeira linha.
   No exemplo pronto, essa equação vem do campo `question` do dataset.
4. **Verificação matemática.** O backend normaliza a notação e analisa as
   expressões. Compara cada par de linhas e destaca a primeira passagem que
   altera a solução. Linhas fora do recorte pedem revisão.
5. **Hipótese operacional.** O código tenta reconhecer padrões de mudança de
   sinal, distribuição de termos, isolamento da incógnita e alteração numérica.
   Pode retornar mais de uma hipótese ou uma passagem sem padrão definido.
6. **Pedido de pista.** Quando solicitado pelo aluno, o Qwen de texto recebe as
   linhas, a análise, o nível da pista, as perguntas anteriores e a dúvida do
   aluno. O contexto do protótipo não inclui o gabarito nem a explicação do
   professor fornecidos pelo dataset.
7. **Controle da saída.** O código verifica o formato da pergunta e padrões
   explícitos de entrega da resposta. Uma saída recusada ou uma falha no modelo
   aciona uma pergunta de apoio previamente escrita, identificada na tela.
8. **Nova tentativa.** O aluno digita os passos refeitos. O backend mantém a
   equação original válida como referência e repete a verificação. Passos
   equivalentes com a incógnita isolada na última linha permitem concluir a
   resolução. Essa conclusão não mede aprendizagem ou compreensão.
9. **Registro e agregação.** A sessão é salva. O mapa conta somente as sessões
   cuja contribuição foi autorizada, usando as hipóteses operacionais atuais.

São permitidas até três pistas por tentativa e até trinta tentativas por sessão.
Uma primeira linha rejeitada por não representar uma equação válida com solução
única pode ser corrigida; uma equação original válida não pode ser substituída
por outra de solução diferente para obter a conclusão.

## Como a matemática é verificada

O parser de [`matematica.py`](backend/matematica.py) usa `ast.parse` para ler a
estrutura da expressão e converter somente operações permitidas para SymPy,
sem executar o texto como código Python. Regex normaliza sinais, multiplicação
implícita e algumas frações em LaTeX. Denominadores com incógnita são rejeitados
antes da simplificação para não perder restrições de domínio.

Para uma igualdade, o código obtém a forma `a*x + b = 0`. Duas linhas com
coeficientes `a,b` e `c,d`, com `a` e `c` não nulos, são consideradas equivalentes
quando `b*c - d*a = 0`. Isso permite comparar a solução sem exigir textos iguais
ou uma sequência única de passos intermediários.

As regras de diagnóstico tentam reconstruir transformações incorretas entre
duas linhas. Reconhecer uma operação observável não determina por si só uma
causa como desatenção, dificuldade conceitual ou erro de cópia. A integração
futura das sete categorias precisa de avaliação própria.

## Modelos e classificação: implementado e experimental

Os dois Qwens são modelos pré-treinados utilizados por inferência. Não há
fine-tuning ou aprendizagem automática com as novas tentativas do aluno.
Ollama é o serviço que carrega e executa os modelos; não é um terceiro modelo.

As chamadas usam esquema JSON, `stream=false`, `temperature=0`, limite de 320
tokens gerados e timeout de 150 segundos. Temperatura zero não deve ser tratada
como garantia de correção ou de reprodução idêntica. Após a chamada visual,
`keep_alive=0` solicita descarregar esse modelo; o modelo de texto usa retenção
de cinco minutos.

O classificador pretendido deve produzir um dos códigos oficiais:
`erro_calculo`, `erro_compreensao`, `lacuna_conhecimento`, `erro_estrategia`,
`erro_transcricao`, `erro_raciocinio` ou `erro_atencao`. O rótulo verdadeiro é
referência de avaliação; não é entrada na classificação da amostra de teste.
Erro de transcrição nessa taxonomia significa erro cometido pelo aluno ao copiar,
e deve ser distinguido de um erro do leitor visual.

O experimento [`classificacao_v3`](../exp/scratchmath/classificacao_v3/README.md)
comparou regras, regex, reconstrução simbólica e árvores CART, usando 57 folhas
reais e cinco partições por enunciado. As árvores tinham profundidade máxima 3
e folha mínima 3, com condições com e sem balanceamento. Os modelos treinados
por partição serviram à avaliação fora do treino, não à API da plataforma.

O ScratchMath é usado para experimentos e para o exemplo rastreável da interface.
Não existe busca de respostas no dataset durante o upload de uma nova foto.
O exemplo pronto carrega uma leitura já registrada; não chama novamente o Qwen
visual. O protótipo não usa RAG, banco vetorial, grafo de conhecimento ou GNN.
A árvore sintática do parser é uma estrutura interna para interpretar expressões,
não um modelo de aprendizagem do aluno. A MLP em grafo existente na raiz do
repositório pertence ao exercício Heart Disease e não participa da Math Trace.

## API e dados persistidos

| Rotas principais | Uso |
|---|---|
| `GET /api/health` | Consultar o serviço e a presença dos modelos no Ollama |
| `GET /api/example` | Recuperar entradas e procedência do exemplo ScratchMath |
| `POST /api/transcribe` | Receber a foto e solicitar a leitura |
| `POST /api/sessions` | Criar uma resolução com linhas confirmadas |
| `GET /api/sessions` e `GET /api/sessions/{id}` | Consultar histórico e sessão |
| `POST /api/sessions/{id}/hints` | Pedir uma pista |
| `POST /api/sessions/{id}/attempts` | Enviar outra tentativa |
| `PATCH /api/sessions/{id}/consent` | Alterar autorização para contribuição |
| `POST /api/sessions/{id}/help` | Registrar necessidade de ajuda localmente |
| `DELETE /api/sessions/{id}` | Excluir a sessão e sua contribuição |
| `GET /api/atlas` | Obter contagens agregadas autorizadas |

O SQLite usa uma tabela `sessions`, com identificador UUID, data de criação e
um JSON contendo linhas, equação original, fonte, análises, tentativas, pistas,
consentimento e sinalização de ajuda. O arquivo padrão é `.data/atlas.sqlite3`,
ignorado pelo Git. O nome interno anterior foi preservado por compatibilidade.

Fotos enviadas permanecem em memória durante o processamento e não são gravadas
pelo backend. Linhas, dúvidas e pistas são persistidas; o texto livre pode conter
informações pessoais se o usuário as escrever. A saída agregada não inclui fotos,
nomes ou respostas individuais. Isso não equivale a uma garantia formal de
anonimato, especialmente em grupos pequenos.

Não há autenticação, separação por aluno/turma ou perfis de acesso nesta versão.
O histórico é do servidor local. O sinal de ajuda não envia mensagem ao professor.
O consentimento controla a contribuição ao mapa, não a criação do histórico.

## Execução, evidências e limites

[`rodar.sh`](rodar.sh) inicia Uvicorn no endereço local; o build React deve estar
pronto. Os modelos precisam estar instalados e o Ollama em execução. Variáveis
`ATLAS_OLLAMA_URL`, `ATLAS_VISION_MODEL`, `ATLAS_HINT_MODEL` e `ATLAS_DATA_PATH`
configuram o serviço. Não há implantação pública comprovada ou execução mobile
autônoma nesta entrega.

Os registros de [`verificacao/`](verificacao/README.md) documentam 17 testes da
API aprovados, build do React e percurso da amostra real no navegador. Os testes
da API usam modelo substituto e banco temporário; não medem acurácia de IA.
Também há chamadas reais registradas: a leitura visual apresentou uma linha
incorreta, e uma pergunta do modelo foi rejeitada e substituída pelo apoio.
Essas execuções não demonstram qualidade pedagógica validada.

O filtro de pistas é uma barreira programada, não uma garantia semântica de que
nenhuma resposta ou orientação incorreta chegará ao aluno. A classificação nas
sete categorias, a utilidade das pistas e a aprendizagem ainda precisam de
avaliação específica. O documento histórico [`flx/arquitetura.md`](../flx/arquitetura.md)
contém a proposta anterior com TrOCR e celular; não deve ser apresentado como
descrição da implementação web atual.

## Texto técnico para apresentar o projeto

> A Math Trace combina uma interface React com TypeScript, uma API Python em
> FastAPI e inferência local pelo Ollama. O Qwen2.5-VL 3B transcreve a resolução
> fotografada, que passa pela conferência do aluno. Um parser restrito e o SymPy
> verificam a equivalência entre as igualdades e localizam a primeira passagem
> inconsistente. Regras matemáticas levantam hipóteses operacionais para orientar
> a geração de perguntas pelo Qwen2.5 1.5B. As perguntas passam por um filtro e,
> quando recusadas, são substituídas por apoio identificado. O SQLite registra
> tentativas e pistas, e a interface apresenta o histórico e contagens autorizadas.
> O classificador final nas sete categorias do ScratchMath ainda precisa ser
> integrado e avaliado, assim como o efeito das pistas sobre a aprendizagem.
