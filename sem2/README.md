# sem2 · seminário · iteração 2, demonstração

Artefato do **Atlas do Erro**, separado das outras atividades da disciplina.

- **Roteiro da apresentação:** [sem2.md](sem2.md), com as quatro frases, a fala de cada slide, os tempos cronometrados e o ensaio cético.
- **Slides da apresentação:** [sem2.pptx](sem2.pptx), 5 slides com notas do apresentador, gerados por [gerar_slides.js](gerar_slides.js).
- **Código da demonstração:** [demo.py](demo.py), que executa o pipeline ponta a ponta (recorte pelos vãos, TrOCR, SymPy, Qwen local via Ollama), mede o tempo e pico de memória, e registra o log em [execucoes.jsonl](execucoes.jsonl).
- **Versão fixada:** commit [`81febaa`](https://github.com/andrezacfalcao/project-ai4good/commit/81febaa).

## Como rodar a demonstração ao vivo

Na raiz do repositório, com o Ollama ativo em `localhost:11434`:

```bash
# Caso normal (slide 1 - ponta a ponta):
HF_HUB_OFFLINE=1 tec/.venv/bin/python sem2/demo.py tec/cadernos/caderno-1.png

# Caso da falha real na folha pautada (slide 3):
HF_HUB_OFFLINE=1 tec/.venv/bin/python sem2/demo.py exp/piloto/dados/imagens/sem_erro-06.png
```

## Como gerar os slides de novo

```bash
NODE_PATH=/tmp/sem2-node/node_modules node sem2/gerar_slides.js
```
