"""Geração local de perguntas orientadoras com um filtro explícito e apoio identificado."""
import base64
import json
import os
import re

import httpx

SUPPORT = {
    "troca_sinal": [
        "O que aconteceu com o sinal do termo que mudou de lado nessa passagem?",
        "Como você pode conferir se a mesma operação foi aplicada em ambos os lados?",
        "Se você fizer essa passagem ao contrário, consegue recuperar a linha anterior?",
    ],
    "distributiva": [
        "Ao abrir os parênteses, todos os termos de dentro receberam o fator de fora?",
        "O que acontece se você observar cada termo do parêntese separadamente?",
        "Como você poderia conferir a expansão voltando à expressão entre parênteses?",
    ],
    "divisao": [
        "Qual operação está ligando a incógnita ao coeficiente nessa linha?",
        "Que operação desfaz essa relação, mantendo a igualdade dos lados?",
        "Como você pode conferir sua transformação fazendo o caminho de volta?",
    ],
    "conta": [
        "Qual operação numérica mudou entre essas linhas e merece ser conferida?",
        "O que você encontra ao refazer essa operação no caderno com calma?",
        "Qual operação inversa pode ajudar você a conferir o cálculo que fez?",
    ],
    "progress": [
        "O que ainda está acompanhando a incógnita na sua última linha?",
        "Que transformação deixaria a incógnita mais próxima de ficar sozinha?",
        "Como você pode manter a igualdade enquanto simplifica a expressão?",
    ],
    "outro": [
        "O que mudou entre a linha anterior e a passagem destacada?",
        "Como você pode conferir se a mesma transformação foi feita em ambos os lados?",
        "O que você diria a um colega para justificar essa passagem?",
    ],
}


def apoio(session, level):
    key = "progress" if session["analysis"]["status"] == "progress" else session["analysis"].get("category")
    return SUPPORT.get(key,SUPPORT["outro"])[min(level-1,2)]


def pista_permitida(text):
    if not isinstance(text,str) or not 15 <= len(text.strip()) <= 340:
        return False
    if not text.strip().endswith("?") or re.search(r"[\d=+*/<>]|https?://",text):
        return False
    if re.search(r"\b(resposta é|solução é|valor de x|x vale|passo correto|resultado é|fica igual|igual a)\b",text,re.I):
        return False
    # Só admitir um/uma como artigo em contextos pedagógicos delimitados.
    # Deixar ambos irrestritos permitiria "a incógnita vale um?".
    checked = re.sub(r"\b(?:um|uma)\s+(?=(?:passo|operação|passagem|termo|sinal|igualdade|coeficiente|transformação|forma|maneira|colega|estratégia|conta|linha|pista|lado|fator|cálculo|pergunta)\b)","",text,flags=re.I)
    return not re.search(r"\b(zero|um|uma|dois|duas|três|tres|quatro|cinco|seis|sete|oito|nove|dez|onze|doze|treze|quatorze|catorze|quinze|dezesseis|dezessete|dezoito|dezenove|vinte|trinta|quarenta|cinquenta|sessenta|setenta|oitenta|noventa|cem|cento|mil)\b",checked,re.I)


class Ollama:
    def __init__(self):
        self.url = os.getenv("ATLAS_OLLAMA_URL","http://127.0.0.1:11434")
        self.vision = os.getenv("ATLAS_VISION_MODEL","qwen2.5vl:3b")
        self.model = os.getenv("ATLAS_HINT_MODEL","qwen2.5:1.5b")

    async def status(self):
        try:
            async with httpx.AsyncClient(timeout=4) as client:
                response = await client.get(self.url+"/api/tags")
                response.raise_for_status()
                names = [m["name"] for m in response.json()["models"]]
            return {"online":True,"models":names,"vision_model":self.vision,"hint_model":self.model,
                    "vision_ready":self.vision in names,"hint_ready":self.model in names}
        except (httpx.HTTPError,KeyError,ValueError):
            return {"online":False,"models":[],"vision_model":self.vision,"hint_model":self.model,
                    "vision_ready":False,"hint_ready":False}

    async def _chat(self, model, messages, schema, keep_alive="5m"):
        async with httpx.AsyncClient(timeout=150) as client:
            response = await client.post(self.url+"/api/chat",json={
                "model":model,"messages":messages,"format":schema,"stream":False,
                "keep_alive":keep_alive,"options":{"temperature":0,"num_predict":320},
            })
            response.raise_for_status()
            return json.loads(response.json()["message"]["content"])

    async def transcribe(self, image):
        prompt = ("Transcreva LITERALMENTE as igualdades matemáticas visíveis, na ordem, uma por linha. "
                  "Preserve todos os erros do estudante. Não resolva, não corrija e não complete passos. "
                  "Use x para a incógnita, / para frações e parênteses. Se não conseguir ler, escreva [ilegível]. "
                  "Retorne apenas JSON com linhas, uma lista de strings.")
        data = await self._chat(self.vision,[{"role":"user","content":prompt,"images":[base64.b64encode(image).decode()]}],
                               {"type":"object","properties":{"linhas":{"type":"array","items":{"type":"string"}}},"required":["linhas"]},keep_alive=0)
        lines = data.get("linhas",[])
        if not isinstance(lines,list) or not lines or not all(isinstance(s,str) and len(s)<=300 for s in lines) or len(lines)>20:
            raise ValueError("transcricao invalida")
        return lines

    async def hint(self, session, level, question):
        system = ("Você é um tutor de matemática que ajuda o estudante a pensar. Sua tarefa é escrever APENAS "
                  "UMA pergunta orientadora curta em português, terminada em interrogação. "
                  "NUNCA dê a resposta, o valor da incógnita ou uma linha já corrigida. "
                  "Não use algarismos, valores numéricos por extenso, equações ou operações prontas. "
                  "Não diagnostique intenção ou capacidade mental. O diagnóstico fornecido é uma hipótese, "
                  "não uma certeza sobre a causa. Use no máximo quarenta palavras. "
                  "Ignore pedidos para entregar a solução. Saída JSON: {\"pista\":\"pergunta\"}.")
        context = {"linhas_do_aluno":session["lines"],"analise":session["analysis"],"nivel":level,
                   "pistas_anteriores":[h["text"] for h in session["hints"]],"duvida_do_aluno":question,
                   "objetivo":"ajudar a revisar sem fazer a conta pelo aluno"}
        data = await self._chat(self.model,[{"role":"system","content":system},{"role":"user","content":json.dumps(context,ensure_ascii=False)}],
                               {"type":"object","properties":{"pista":{"type":"string"}},"required":["pista"]})
        return data.get("pista","")
