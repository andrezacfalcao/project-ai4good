# Math Trace · protótipo web

Fluxo do aluno em React: foto → conferência da transcrição → análise dos passos →
pergunta orientadora → nova tentativa. Histórico e mapa agregado da turma usam
dados locais reais, com contribuição opcional. A identidade usa a logo fornecida
pela autora, azul-marinho `#182048`, roxo `#7858d8` e lavanda.

Esta pasta contém a plataforma. Os artefatos e resultados anteriores permanecem
em suas próprias pastas; os documentos históricos ainda podem usar Atlas do Erro.

**Documentação técnica:** [arquitetura, componentes, modelos, API, dados e limites](ARQUITETURA.md).

## Executar

Requer Python 3.11+, Node 20.19+ ou 22.12+ e Ollama instalado e em execução.
Na raiz do repositório:

```bash
python3 -m venv plataforma/.venv
plataforma/.venv/bin/python -m pip install -r plataforma/requirements-lock.txt
npm --prefix plataforma/frontend ci
npm --prefix plataforma/frontend run build
ollama pull qwen2.5vl:3b
ollama pull qwen2.5:1.5b
bash plataforma/rodar.sh
```

Abra <http://127.0.0.1:8000>. API documentada em <http://127.0.0.1:8000/docs>.
Sem os modelos, é possível conferir o exemplo real ou digitar as linhas;
perguntas de apoio substitutas aparecem explicitamente identificadas.
Não há publicação pública ou serviço hospedado nesta entrega.

Para desenvolvimento do frontend, execute `npm --prefix plataforma/frontend run dev`
com o backend aberto. O Vite encaminha `/api` para a porta 8000.

## Exemplo real e rastreabilidade

O botão **Explorar ScratchMath** abre a amostra `000`, ID
`a0916973ce57681ca8bddd2cae12d15d`, do mesmo recorte usado no Ciclo 2.
A foto original foi recuperada de
[songdj/ScratchMath](https://huggingface.co/datasets/songdj/ScratchMath),
subset `middle`, split `train`. Atribuição: Songdj e autores do ScratchMath;
licença declarada pelo dataset: **CC-BY-NC-SA-4.0**, aplicável à foto e aos dados
redistribuídos aqui. A logo foi fornecida pela autora do projeto.

As linhas são exatamente `seq_ancorada` do arquivo
[`OCR_qwen25vl_3b.jsonl`](../exp/scratchmath/resultados_v2/OCR_qwen25vl_3b.jsonl):
enunciado, duas linhas transcritas pelo Qwen e resposta escrita pelo aluno.
A tela distingue essas origens. É uma **leitura já registrada**, sem nova
inferência ao abrir o exemplo. Upload de uma foto chama efetivamente o modelo.

`dados/exemplo.json` exporta somente entradas permitidas e hashes de procedência.
Gabarito, solução do professor, categoria e explicação do erro do dataset não são
enviados à análise nem ao modelo de pistas. A resposta do aluno pode estar errada.
O script `tools/preparar_exemplo.py` recupera a foto sem edição e recompõe esse
arquivo a partir do experimento existente. O endpoint remoto pode mudar; o hash
registrado permite conferir a cópia atual.

Os pequenos exemplos algébricos em `tests/` são fixtures de teste da API, não
amostras experimentais nem estimativa de acurácia. O exemplo sintético com imagem
foi retirado da interface.

## Componentes e decisões

| Parte | Executado localmente | Alternativa somente consultada |
|---|---|---|
| Interface | React + TypeScript + Vite, conforme pedido | Vue |
| API | FastAPI, validação de entrada e chamadas assíncronas | Flask |
| Leitura | Qwen2.5-VL 3B no Ollama | Comparações com Pix2Text, TrOCR e Qwen 7B estão nos experimentos anteriores |
| Verificação | SymPy, reaproveitando o parser e as hipóteses operacionais do experimento v3 | Árvore de decisão não foi adotada como diagnóstico final |
| Perguntas | Qwen2.5 1.5B, filtro de saída e apoio identificado | Ainda exige avaliação pedagógica específica |
| Persistência | SQLite no servidor local | Sem banco remoto nesta versão |

Fontes oficiais consultadas: [React](https://react.dev/learn/build-a-react-app-from-scratch),
[Vue](https://vuejs.org/guide/introduction.html), [FastAPI](https://fastapi.tiangolo.com/),
[Flask](https://flask.palletsprojects.com/en/stable/),
[Ollama Chat](https://docs.ollama.com/api/chat).
React/Vite são adequados ao protótipo local com API Python; isto não implementa
SSR ou um framework completo de aplicação. Nenhuma alternativa apenas consultada
é apresentada como benchmark executado.

## Limitações atuais

- Somente equações do primeiro grau em `x`, com solução única, na gramática do parser.
  Linhas não reconhecidas pedem conferência; não viram diagnóstico automático.
- A primeira linha confirmada ancora o exercício. No upload livre, o aluno precisa
  incluir o enunciado nessa linha: só fotografar passos pode ocultar um erro inicial.
- Equivalência entre igualdades identifica uma passagem inconsistente; não prova
  a causa cognitiva do erro nem a qualidade didática da pista. A categoria é hipótese.
- Três perguntas por tentativa. O filtro bloqueia formas explícitas de resposta,
  mas não garante ausência de dicas excessivas ou de erros semânticos. Se rejeitada
  ou indisponível, a saída é substituída por pergunta de apoio visível na tela.
- Sem contas, autenticação, separação por turma ou sincronização entre dispositivos.
  Histórico e mapa pertencem ao servidor local. Não expor esta API à internet.
- Fotos enviadas não são persistidas. Linhas, tentativas, perguntas e consentimento
  ficam em `.data/atlas.sqlite3`, ignorado pelo Git. O mapa só agrega resoluções
  autorizadas; o pedido de ajuda é uma sinalização local, sem mensagem ao professor.
- Não há evidência nova de ganho de acurácia ou aprendizagem. A avaliação pedagógica
  e o piloto com alunos/professores continuam pendentes.

## Verificação

```bash
cd plataforma
.venv/bin/python -m unittest discover -s tests -v
cd frontend
npm run build
```

Testes integrados usam modelo substituto e banco temporário; verificam contratos,
persistência, consentimento, limite de pistas, bloqueio de resposta explícita,
revisão de leitura e a correspondência do exemplo real com o experimento.
Registros de execução real e capturas ficam em [`verificacao/`](verificacao/).
As correções digitadas durante QA foram feitas pelo operador, não entregues pela IA.

As variáveis `ATLAS_OLLAMA_URL`, `ATLAS_VISION_MODEL`, `ATLAS_HINT_MODEL` e
`ATLAS_DATA_PATH` configuram o serviço. Os nomes internos anteriores foram mantidos
por compatibilidade; a marca pública é Math Trace. A interface usa fontes Google
com fallback para fontes do sistema; sem internet o fluxo continua funcional.
