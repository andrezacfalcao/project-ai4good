"""Regra das correções típicas: o plano B do flx, sem modelo de linguagem.

O SymPy já achou a quebra: a primeira linha que não é equivalente à anterior.
Dado o par (linha anterior, linha quebrada), a regra reconstrói as correções
típicas de sala de aula e escolhe a categoria cuja reconstrução fica
exatamente igual à linha que o aluno escreveu:

1. troca_sinal  — o sinal devolvido: e se o termo tivesse passado para o
   outro lado da igualdade SEM trocar o sinal? se a reconstrução der a linha
   do aluno, foi troca de sinal.
2. distributiva — a distributiva refeita: se a linha anterior tem
   parênteses, e se o aluno tivesse multiplicado só o x e esquecido o resto?
3. divisao      — a divisão refeita: no isolamento final, e se o aluno
   tivesse subtraído o coeficiente em vez de dividir?
4. conta        — a conta refeita: e se a passagem estiver no lugar, mas o
   número do resultado estiver errado?
5. outro        — nenhuma reconstrução encaixa; chama o professor.

Emenda 3 do exp.md: "o SymPy testa, na linha errada, o sinal devolvido, a
distributiva refeita e a conta refeita". A divisão refeita é a conta do
isolamento final. As pistas são a lista do professor, escritas antes e sem
números, para não entregar a resposta.

Limitações declaradas: a regra só é chamada quando o SymPy acha quebra
(resolução sem quebra não recebe pista); no piloto, o termo movido está
sempre no lado esquerdo, e a regra não tenta padrões diferentes dele —
quando não reconhece, responde "outro" em vez de chutar.

Chamada: classificar("2x + 8 = 20", "2x = 28") -> ("troca_sinal", pista)

Auto-teste: tec/.venv/bin/python -I exp/piloto/regra_tipica.py
"""
from sympy import Add, Eq, Symbol, solveset
from sympy.parsing.sympy_parser import implicit_multiplication_application, parse_expr, standard_transformations

X = Symbol("x")
TR = standard_transformations + (implicit_multiplication_application,)

PISTAS = {
    "troca_sinal": "Ao passar um termo para o outro lado da igualdade, o sinal troca. Veja o termo que mudou de lado nesta linha e refaça a passagem conferindo o sinal.",
    "distributiva": "Ao abrir parênteses, o número de fora multiplica todos os termos de dentro. Confira se algum termo do parêntese ficou sem multiplicar nesta linha.",
    "divisao": "Para isolar o x, divida os dois lados pelo número que acompanha o x; não subtraia. Refaça esta última linha.",
    "conta": "Refaça a conta desta linha número por número e compare com a linha anterior: um dos resultados não bate.",
    "outro": "Nenhuma das correções típicas encaixa nesta passagem. Mostre esta linha ao professor.",
}


def lados(linha):
    """(esquerda, direita) como expressões, ou None se a linha não parseia."""
    if "=" not in linha:
        return None
    try:
        a, b = linha.lower().replace("$", "").split("=", 1)
        return parse_expr(a, transformations=TR), parse_expr(b, transformations=TR)
    except Exception:
        return None


def equivale(p1, p2):
    """Duas equações são equivalentes se têm a mesma solução em x."""
    try:
        return solveset(Eq(p1[0], p1[1]), X) == solveset(Eq(p2[0], p2[1]), X)
    except Exception:
        return False


def constantes(expr):
    """Os termos numéricos de um lado da igualdade (os que não têm o x)."""
    return [t for t in Add.make_args(expr) if not t.free_symbols]


def e_numero(expr):
    return not expr.free_symbols


def sem_trocar(L1, b, lado):
    """A reconstrução do erro de sinal: o termo b muda de lado SEM trocar o sinal."""
    if lado == 0:
        return (L1[0] - b, L1[1] + b)
    return (L1[0] + b, L1[1] - b)


def distributiva_parcial(expr, linha_anterior):
    """a(x + b) -> a*x + b: multiplicou só o x e esqueceu o resto do parêntese.

    O parse_expr já expande a distributiva (a(x + b) chega aqui como a*x + a*b),
    então a reconstrução sai dos coeficientes expandidos: o b que o aluno
    esqueceu de multiplicar é a*b dividido por a.
    """
    if "(" not in linha_anterior:
        return None
    a = expr.coeff(X)
    termos = constantes(expr)
    if a == 0 or len(termos) != 1:
        return None
    return a * X + termos[0] / a


def classificar(anterior, quebrada):
    """(categoria, pista) para a passagem quebrada; 'outro' quando nada encaixa."""
    L1, L2 = lados(anterior), lados(quebrada)
    if L1 is None or L2 is None:
        return "outro", PISTAS["outro"]
    # 1. troca de sinal: a linha do aluno é a passagem sem trocar o sinal.
    for lado in (0, 1):
        for b in constantes(L1[lado]):
            if equivale(sem_trocar(L1, b, lado), L2):
                return "troca_sinal", PISTAS["troca_sinal"]
    # 2. distributiva: multiplicou só o x dentro do parêntese.
    for lado in (0, 1):
        parcial = distributiva_parcial(L1[lado], anterior)
        if parcial is not None:
            candidato = (parcial, L1[1]) if lado == 0 else (L1[0], parcial)
            if equivale(candidato, L2):
                return "distributiva", PISTAS["distributiva"]
    # 3. divisão: no isolamento, subtraiu o coeficiente em vez de dividir;
    #    outro número errado no isolamento é conta.
    if e_numero(L1[1]) and not constantes(L1[0]) and L1[0].diff(X) != 0:
        if L2[0] == X and e_numero(L2[1]):
            coef = L1[0].coeff(X)
            if L2[1] == L1[1] - coef:
                return "divisao", PISTAS["divisao"]
            return "conta", PISTAS["conta"]
    # 4. conta: a passagem no lugar (o termo saiu do lado certo), número errado.
    for b in constantes(L1[0]):
        if L2[0] == L1[0] - b and e_numero(L2[1]):
            return "conta", PISTAS["conta"]
    if L2[0] == L1[0] and e_numero(L2[1]) and e_numero(L1[1]) and L2[1] != L1[1]:
        return "conta", PISTAS["conta"]
    return "outro", PISTAS["outro"]


if __name__ == "__main__":
    exemplos = [
        ("2x + 8 = 20", "2x = 28", "troca_sinal"),
        ("6x - 4 = 14", "6x = 12", "conta"),
        ("4(x + 3) = 28", "4x + 3 = 28", "distributiva"),
        ("6x = 54", "x = 48", "divisao"),
        ("2X + S= 21", "2X=16", "outro"),  # leitura com ruido: o 5 virou S
        ("2x + 3 = 10", "5x = 7", "outro"),  # quebra sem estrutura tipica
    ]
    for anterior, quebrada, esperado in exemplos:
        categoria, pista = classificar(anterior, quebrada)
        marca = "ok " if categoria == esperado else "???"
        print(f"{marca} {anterior!r} -> {quebrada!r}: {categoria}")
