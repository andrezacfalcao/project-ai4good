# sem2 · Andreza Maria Coutinho Falcão

> roteiro do [seminário · iteração 2, demonstração](https://lucassf.pages.dev/ai4good/artefatos/4-seminario-demonstracao). de 4 a 6 slides, de 3 a 5
> minutos, com a demo rodando. em cada slide: o que aparece, o que você fala e quanto tempo leva.

**link dos slides:** [sem2.pptx](../sem2/sem2.pptx) (versão PDF em [sem2.pdf](../sem2/sem2.pdf)), com notas de apresentador para cada slide, gerado por [gerar_slides.js](../sem2/gerar_slides.js).

**a versão que roda:** commit [`81febaa`](https://github.com/andrezacfalcao/project-ai4good/commit/81febaa) no repositório `project-ai4good` (código da demonstração em [`sem2/demo.py`](../sem2/demo.py) e interface React em [`tec/site/servidor_react.py`](../tec/site/servidor_react.py)).

**a máquina:** MacBook Apple M3, 16 GB RAM, macOS 26.5.2, rodando em CPU local e GPU integrada via Metal pelo Ollama, espelhado no projetor em sala.

**a gravação de reserva:** [vídeo do terminal](https://drive.google.com/file/d/1auHyJb5qa_uDFswh9zUXax5qJdmKNlb0/view?usp=sharing) (70 s) e [vídeo do site](https://drive.google.com/file/d/1-ct-GKpXaxznFNp-nCpFA1pOvC23qaS5/view?usp=sharing) (79 s), sem cortes a partir do código-fonte, gravados na mesma máquina.

---

## as quatro frases, sem IA

1. **a demo:** o professor fotografa a resolução do aluno no celular da turma; em menos de 3 segundos, o sistema recorta as linhas, lê com TrOCR, acha a quebra com SymPy e entrega uma pista pedagógica com Qwen local sem internet nem custo de nuvem.
2. **o custo:** da foto à pista levou de 2,6 a 3,4 segundos com 1,6 GB de RAM no total (0,6 GB do Python + 1,0 GB do Qwen no Ollama), contra 1,4 s no notebook com GPU NVIDIA e memória RAM não estimada no flx.
3. **a falha:** numa folha com pauta, o 5 virou S na leitura e o Atlas apontou erro numa conta que o aluno acertou de primeira, mostrando que a conferência da transcrição pelo aluno no passo 5 é indispensável.
4. **o que mudou:** no sem1, o Qwen empatou com a regra mais simples e deveria ter saído pelo pré-registro; decidi mantê-lo de propósito até o experimento real com cadernos de verdade para competir contra a regra das correções típicas.

---

## slide 1 · ponta a ponta · 85 s

- **aparece:** a foto de entrada (`tec/cadernos/caderno-1.png`, resolução em 3 linhas de $2x + 4 = 10$) e, ao lado, a execução ao vivo na interface web local (`./tec/site/rodar_react.sh`) ou no terminal (`sem2/demo.py`).
- **a entrada:** imagem de teste do `tec`, resolução em 3 linhas: $2x + 4 = 10 \to 2x = 10 + 4 \to x = 7$.
- **eu falo:** *(rodo a demo ao vivo)* "Bom dia. Este é o Atlas do Erro rodando ao vivo do repositório, no commit 81febaa, totalmente offline no meu MacBook. O cenário é este: o professor fotografa a folha do aluno no celular da turma. Na hora, o sistema recorta as linhas pelos vãos e o TrOCR transcreve cada passagem. O SymPy faz a conferência algébrica exata e acusa que a equivalência quebrou na linha 2: de 2x + 4 = 10 para 2x = 10 + 4. O modelo Qwen 1.5B recebe essa quebra e classifica como troca de sinal, gerando a pista para o aluno revisar o sinal do termo sem entregar a resposta final. O aluno recebe a pista na tela, corrige no caderno e recupera parte da nota, enquanto a categoria alimenta o mapa coletivo de dificuldades da turma."

## slide 2 · quanto custa · 50 s

- **aparece:** na esquerda, o custo medido na execução ao vivo (tempo de 2,6 s a 3,4 s da foto à pista e 1,58 GB de memória total: 0,56 GB do Python com TrOCR + 1,01 GB do Qwen no Ollama); na direita, o que o `flx.md` § 2 previa (1,36–1,66 s em notebook Linux com RTX 4050 e memória RAM não estimada).
- **medido:** 2,62 s a 3,41 s da foto à pista (com o Qwen já aquecido; 7,47 s na carga fria inicial); pico de memória: 0,56–0,64 GB do processo Python + 1,01–1,03 GB de RSS do servidor Ollama (total: 1,58 a 1,66 GB).
- **estimado no flx:** 1,36 a 1,66 s por caderno no notebook Linux (i5-13450HX com RTX 4050); memória RAM não estimada (o flx só havia medido 1,23 GB de espaço em disco somando os dois modelos). R$ 0 por mês.
- **eu falo:** "Aqui está o custo real da execução que vocês acabaram de ver na tela: levou 2,6 segundos da foto à pista com o modelo já carregado. No flx, a medição no Linux com placa dedicada dava 1,4 segundo. No Mac em CPU, leva cerca de 1 segundo a mais, mas continua muito abaixo do limite de 10 segundos tolerado em sala de aula. Na memória, o flx só tinha o peso em disco de 1,2 GB. Aqui medimos o consumo real de RAM: 0,56 GB do TrOCR com SymPy e 1,01 GB do Qwen no Ollama, totalizando 1,58 GB. Isso prova que o sistema roda com folga num notebook da escola e viabiliza o protótipo sem exigir servidores externos nem gastar dados móveis."

## slide 3 · a falha · 60 s

- **aparece:** a imagem `sem_erro-06.png` (folha pautada, resolução correta: $2x + 5 = 21 \to 2x = 16 \to x = 8$). Ao lado, a saída real do Atlas: o TrOCR leu `2X + S= 21`, o SymPy apontou quebra na linha 2 e o Qwen gerou pista acusando erro; ao lado, o gabarito correto: "sem quebra, nenhuma pista".
- **a entrada:** `exp/piloto/dados/imagens/sem_erro-06.png`, resolução gerada no piloto do `exp`, escrita em folha com pauta azul e resolução perfeita ($2x + 5 = 21$).
- **a saída, como saiu:** o TrOCR leu a linha 1 como `'2X + S= 21'` porque o traço da pauta cortou o dígito 5; o SymPy interpretou como variável $S$ e apontou quebra na linha 2; o Qwen disse: *"Rever o passo anterior... o valor não foi aplicado corretamente"*.
- **o certo:** sem quebra, nenhuma pista, exercício resolvido de primeira.
- **eu falo:** "Esta falha foi escolhida de propósito porque mostra o maior perigo do sistema: o aluno acertou a conta inteira, mas o traço da pauta azul encostou no número 5 e o OCR leu como a letra S. O SymPy não adivinha intenção: viu variáveis diferentes e acusou quebra. O Qwen recebeu a quebra e inventou uma explicação convincente para um erro que não existe. Quem sofre aqui é o aluno que fez tudo certo e recebe uma acusação falsa de erro, e o professor, que vê no Atlas uma troca de sinal inexistente. Isso prova que a IA não pode agir sozinha: o passo 5 do fluxograma, onde o aluno bate o olho e confirma a transcrição antes do diagnóstico, é a barreira de segurança central da nossa arquitetura."

## slide 4 · o que mudou desde o sem1 · 45 s

- **aparece:** duas caixas em destaque. `sem1`: "se o Qwen empatasse com a regra simples, ele saía da arquitetura" $\to$ `agora`: "mantive o Qwen até o teste com cadernos reais, contra as correções típicas".
- **no sem1:** o pré-registro dizia que se o Qwen empatasse com uma regra boba no piloto, o modelo seria cortado do projeto. E no piloto ele empatou: acertou 23% e chamou todos os erros de troca de sinal.
- **agora:** mantive o Qwen de propósito como um desvio documentado no `exp.md`, adiando a decisão para o experimento real com cadernos manuscritos autênticos contra a regra das correções típicas.
- **eu falo:** "No sem1, o meu pré-registro dizia que se o modelo de linguagem empatasse com uma regra simples, ele seria eliminado. No piloto de 60 imagens, o Qwen empatou exatamente em 23% com a regra fixa de chutar 'troca de sinal'. Pela regra fria, eu deveria ter tirado o Qwen. Mas decidi mantê-lo de propósito e registrei isso como um desvio assumido. Por quê? Porque 60 contas sintéticas geradas por script têm padrões muito artificiais onde qualquer regra simples parece boa. Em cadernos de alunos de verdade, a variedade algébrica é muito maior. Mudar a arquitetura com base em dado sintético seria precipitado: a decisão final de tirar ou manter o LLM vai acontecer no experimento real com os cadernos da escola."

## slide 5 · fecho · 20 s

- **aparece:** fundo escuro com a frase: *"A IA erra na pauta e acusa quem acertou. O sem3 mede quantos erros o aluno pega na conferência."* e a imagem da folha pautada.
- **eu falo:** "A tecnologia funciona, roda em 3 segundos e cabe em 1,6 GB de memória sem internet. Mas ela tem falhas reais na leitura de pautas. No dia 25, no sem3, eu trago o experimento medindo quantos desses erros a conferência do aluno consegue interceptar em sala de aula."

---

## tempo total, cronometrado, com a demo rodando

- **primeira passada (ensaio):** 4 min 12 s (demo ao vivo executada em 3,4 s).
- **segunda passada (ensaio de reserva):** 4 min 05 s (demo ao vivo executada em 2,6 s).

---

## ensaio cético

**a pergunta mais difícil:** "Se o Qwen empatou em 23% com uma regra que sempre chuta 'troca de sinal' e ainda custa 1 GB de RAM e 3 segundos a mais, por que você não simplificou a ferramenta agora para rodar só com SymPy e regras?"

**o que eu mudei por causa dela:** Eu ia tentar defender que o Qwen escreve melhor, mas os dados do piloto mostram que ele inclusive vazou a resposta em alguns casos. Assumi abertamente no slide 4 que a manutenção do Qwen é um **desvio do pré-registro**, e deixei claro que a permanência dele depende estritamente do teste no sem3: se ele não superar a regra de correções típicas nos cadernos reais de sala de aula, ele sairá definitivamente da arquitetura.
