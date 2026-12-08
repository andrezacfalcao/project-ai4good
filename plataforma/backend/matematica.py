"""Base reaproveitada de exp/scratchmath/classificacao_v3/metodos.py.

Não recebe gabarito, identificação de aluno ou explicação do dataset.
"""
import ast
import math
import re

import sympy as sp

X = sp.Symbol("x")
MAPA = {"troca_sinal": "lacuna_conhecimento", "distributiva": "lacuna_conhecimento",
        "divisao": "lacuna_conhecimento", "conta": "erro_calculo"}

LABELS = {"troca_sinal": "Mudança de sinal", "distributiva": "Distribuição dos termos",
          "divisao": "Isolamento da incógnita", "conta": "Operação numérica",
          "ambiguo": "Mais de uma hipótese", "outro": "Passagem para revisar"}


def analisar(lines, original=None):
    parsed = [equacao(line) for line in lines]
    for i, pair in enumerate(parsed):
        if pair is None or coeficientes(pair)[0] == 0:
            return {"status": "needs_review", "line": i+1, "category": None,
                    "title": "Vamos conferir a leitura?",
                    "detail": "Esta linha não foi reconhecida como uma equação do primeiro grau em x. Confira os símbolos antes de continuar."}
    if original and equacao(original) is not None and not _equivalentes(equacao(original),parsed[0]):
        return {"status": "original_changed", "line": 1, "category": None,
                "title": "O exercício inicial mudou",
                "detail": "Mantenha a equação inicial do exercício e revise os passos seguintes."}
    for i in range(1,len(parsed)):
        if not _equivalentes(parsed[i-1],parsed[i]):
            result = simbolica(lines[i-1],lines[i])
            return {"status": "break", "line": i+1, "category": result["tipo"],
                    "label": LABELS.get(result["tipo"],"Passagem para revisar"),
                    "title": f"Vamos olhar a passagem para a linha {i+1}",
                    "detail": "Essa passagem mudou a solução da igualdade. Você pode usar uma pista para investigar o que aconteceu."}
    last = parsed[-1]
    solved = any(a == X and not b.free_symbols for a,b in (last,tuple(reversed(last))))
    return {"status": "solved" if solved else "progress", "line": None, "category": None,
            "title": "Você encontrou seu caminho!" if solved else "Seu caminho está consistente até aqui",
            "detail": "Seus passos mantêm a igualdade e você isolou a incógnita. A resolução é sua." if solved else "As passagens mantêm a igualdade. Continue no caderno ou peça uma pergunta para pensar no próximo passo."}


def normalizar(s):
    s = s.lower().replace("$", "").replace("−", "-").replace("–", "-")
    for a, b in ((r"\left", ""), (r"\right", ""), (r"\times", "*"),
                 (r"\cdot", "*"), (r"\div", "/"), ("×", "*"), ("÷", "/"),
                 (r"\,", ""), (r"\;", "")):
        s = s.replace(a, b)
    for _ in range(4):
        s = re.sub(r"\\frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}", r"((\1)/(\2))", s)
    s = s.replace("{", "(").replace("}", ")").replace("^", "**")
    s = re.sub(r"\s+", "", s)
    s = re.sub(r"(?<=[0-9x)])(?=[x(])", "*", s)
    s = re.sub(r"(?<=[x)])(?=[0-9])", "*", s)
    return s


def _expr(s, evaluate=True):
    if len(s) > 300 or not re.fullmatch(r"[0-9x.+*/()\-]+", s):
        raise ValueError("expressao fora da gramatica")
    tree = ast.parse(s, mode="eval")
    if sum(1 for _ in ast.walk(tree)) > 100:
        raise ValueError("expressao extensa")

    def convert(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            if not math.isfinite(node.value) or abs(node.value) > 10**9:
                raise ValueError("constante fora do limite")
            return sp.Rational(str(node.value))
        if isinstance(node, ast.Name) and node.id == "x":
            return X
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            return convert(node.operand) if isinstance(node.op, ast.UAdd) else sp.Mul(-1, convert(node.operand), evaluate=evaluate)
        if isinstance(node, ast.BinOp):
            a, b = convert(node.left), convert(node.right)
            if isinstance(node.op, ast.Add): return sp.Add(a, b, evaluate=evaluate)
            if isinstance(node.op, ast.Sub): return sp.Add(a, sp.Mul(-1, b, evaluate=evaluate), evaluate=evaluate)
            if isinstance(node.op, ast.Mult): return sp.Mul(a, b, evaluate=evaluate)
            if isinstance(node.op, ast.Div):
                # O recorte não inclui equações racionais. Não deixar SymPy
                # cancelar x/x e apagar uma restrição de domínio antes da análise.
                if b.free_symbols: raise ValueError("denominador com incognita")
                if sp.simplify(b) == 0: raise ValueError("divisao por zero")
                return sp.Mul(a, sp.Pow(b, -1, evaluate=evaluate), evaluate=evaluate)
            if isinstance(node.op, ast.Pow) and b.is_Integer and 0 <= b <= 2:
                return sp.Pow(a, b, evaluate=evaluate)
        raise ValueError("operacao nao permitida")
    return convert(tree.body)


def equacao(linha, evaluate=True):
    if not isinstance(linha, str) or len(linha) > 600:
        return None
    s = normalizar(linha)
    if s.count("=") != 1:
        return None
    try:
        a, b = (_expr(t, evaluate) for t in s.split("="))
        delta = sp.expand(a-b)
        if not delta.is_polynomial(X) or sp.Poly(delta, X).degree() > 1:
            return None
        if a.has(sp.zoo, sp.oo, sp.nan) or b.has(sp.zoo, sp.oo, sp.nan):
            return None
        return a, b
    except (ValueError, SyntaxError, TypeError, ZeroDivisionError, RecursionError, sp.PolynomialError):
        return None


def coeficientes(eq):
    d = sp.Poly(sp.expand(eq[0]-eq[1]), X)
    return d.nth(1), d.nth(0)


def _mesma_forma(eq1, eq2):
    direct = all(sp.expand(a-b) == 0 for a,b in zip(eq1, eq2))
    reverse = all(sp.expand(a-b) == 0 for a,b in zip(eq1, reversed(eq2)))
    return direct or reverse


def _equivalentes(eq1, eq2):
    a,b = coeficientes(eq1)
    c,d = coeficientes(eq2)
    return a != 0 and c != 0 and sp.expand(b*c-d*a) == 0


def _distribuicoes_parciais(expr):
    for node in expr.atoms(sp.Mul):
        sums = [a for a in node.args if isinstance(a, sp.Add)]
        others = [a for a in node.args if not isinstance(a, sp.Add)]
        if len(sums) != 1 or not others:
            continue
        factor = sp.Mul(*others)
        if factor.free_symbols or factor in (0, 1):
            continue
        terms = sums[0].args
        for i in range(len(terms)):
            partial = factor*terms[i] + sum(t for j,t in enumerate(terms) if j != i)
            yield expr.xreplace({node: partial})


def simbolica(anterior, atual):
    p, q = equacao(anterior), equacao(atual)
    if p is None or q is None:
        return {"tipo": "ilegivel", "categoria": None, "candidatos": []}
    if _equivalentes(p,q):
        return {"tipo": "sem_erro", "categoria": None, "candidatos": []}
    candidates = set()
    for side in (0,1):
        for term in sp.Add.make_args(sp.expand(p[side])):
            if term == 0 or len(sp.Add.make_args(sp.expand(p[side]))) < 2:
                continue
            wrong = (p[0]-term, p[1]+term) if side == 0 else (p[0]+term,p[1]-term)
            if _mesma_forma(wrong,q): candidates.add("troca_sinal")
    raw = equacao(anterior, evaluate=False)
    if raw is not None:
        for side in (0,1):
            for partial in _distribuicoes_parciais(raw[side]):
                wrong = (partial,p[1]) if side == 0 else (p[0],partial)
                if _mesma_forma(wrong,q): candidates.add("distributiva")
    # Isolamento a*x=c: formas tipicas de operacao aplicada no lugar da divisao.
    for lhs,rhs in (p,tuple(reversed(p))):
        a = sp.expand(lhs).coeff(X)
        if a in (0,1) or sp.expand(lhs-a*X) != 0 or rhs.free_symbols:
            continue
        wrong_values = [rhs-a, rhs+a, rhs*a, -rhs/a]
        if rhs != 0: wrong_values.append(a/rhs)
        if any(_mesma_forma((X,v),q) for v in wrong_values): candidates.add("divisao")
    if len(candidates) == 1:
        kind = next(iter(candidates))
    elif candidates:
        kind = "ambiguo"
    else:
        # Conserva a parte em x de um lado e muda so a parte numerica do outro,
        # ou isola x com valor incorreto. E uma descricao operacional, nao causal.
        a,b = coeficientes(p)
        c,d = coeficientes(q)
        same_variable_side = any(
            sp.expand(u-v) == 0 and not s.free_symbols and not t.free_symbols and s != t
            for u,s in (p,tuple(reversed(p))) for v,t in (q,tuple(reversed(q)))
        )
        isolation = a not in (0,1,-1) and any(u == X and not v.free_symbols for u,v in (q,tuple(reversed(q))))
        kind = "conta" if same_variable_side or isolation or (a != 0 and a == c and b != d) else "outro"
    return {"tipo": kind, "categoria": MAPA.get(kind), "candidatos": sorted(candidates)}


def regex_simples(anterior, atual):
    a,b = normalizar(anterior), normalizar(atual)
    if "=" not in a or "=" not in b: return None
    if "(" in a and "(" not in b: return "lacuna_conhecimento"
    # Regex captura a aparencia da transformacao, nao valida a conta.
    if re.search(r"x[+-]\d",a) and not re.search(r"x[+-]\d",b): return "lacuna_conhecimento"
    if re.search(r"(?:^|=)x=|^x=",b) or re.search(r"\d",b): return "erro_calculo"
    return None


def features(anterior, atual):
    a,b = normalizar(anterior), normalizar(atual)
    f = {}
    for key,s in (("antes",a),("depois",b)):
        f.update({f"{key}_tamanho": len(s), f"{key}_numeros":len(re.findall(r"\d+(?:\.\d+)?",s)),
                  f"{key}_mais":s.count("+"), f"{key}_menos":s.count("-"),
                  f"{key}_divisoes":s.count("/"), f"{key}_parenteses":s.count("("),
                  f"{key}_x":s.count("x")})
        eq = equacao(s)
        f[f"{key}_parseavel"] = int(eq is not None)
        f[f"{key}_x_isolado"] = int(eq is not None and any(u == X and not v.free_symbols for u,v in (eq,tuple(reversed(eq)))))
        if eq is not None:
            aa,bb = coeficientes(eq)
            f[f"{key}_coef_sinal"] = float(sp.sign(aa))
            f[f"{key}_coef_modulo"] = min(abs(float(aa)),10000)
            f[f"{key}_const_sinal"] = float(sp.sign(bb))
        else:
            f[f"{key}_coef_sinal"] = f[f"{key}_coef_modulo"] = f[f"{key}_const_sinal"] = 0.0
    result = simbolica(anterior,atual)
    for kind in ("troca_sinal","distributiva","divisao","conta","outro","ambiguo","ilegivel","sem_erro"):
        f["padrao_"+kind] = int(result["tipo"] == kind)
    return f
