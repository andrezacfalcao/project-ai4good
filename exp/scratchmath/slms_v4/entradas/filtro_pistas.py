import re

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
