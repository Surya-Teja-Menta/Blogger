"""Formulas worked out by a computer algebra system instead of by an opinion: `\\int_1^3 k(3-x)dx = \\frac{k}{2}` is false, whatever two
AI models say. Only a line that states a result is judged (numbers on both sides, or an integral, sum or limit with the same unknowns on
both sides): "a^3 = 1/2" is an equation to solve, not a claim. What cannot be read is left alone, so silence is not a proof."""
import json
import re
import subprocess
import sys
from typing import Dict, List

SKIP = re.compile(r"\\(?:text|begin|le|ge|leq|geq|ne|neq|to|implies|Rightarrow|in|pm|mp|cdots|ldots|dots|infty|sim|propto|equiv|mid|partial|vec|hat|bar)(?![A-Za-z])|[<>|!%&]|\\circ|\\log(?!_)|\\(?:sin|cos|tan)[ ({]*\d")          # (degrees and the base of a log are not written)
SIZES = re.compile(r"\\(?:left|right|[Bb]igg?[lr]?|displaystyle|quad|qquad|mathrm(?=\{d\}))(?![A-Za-z])|\\[,;:! ]|\\boxed(?=\{)")
TIMES = re.compile(r"(?<![A-Za-z\\])([abckmnrstxyz])\s*\(")        # k(3-x) is a product, f(x) is not
POINTS = (0.37, 1.31, 2.23)             # values tried for each unknown
_done: Dict[str, str] = {}              # lines judged already: the script is read several times
CLOSE = 0.01                            # a rounded result is a true one


def _pieces(tex: str) -> List[str]:
    """The sides of `a = b \\approx c`, split only outside brackets."""
    out, depth, start, i = [], 0, 0, 0
    while i < len(tex):
        if tex[i] in "{([":
            depth += 1
        elif tex[i] in "})]":
            depth -= 1
        elif depth == 0 and (tex[i] == "=" or tex.startswith("\\approx", i)):
            out.append(tex[start:i])
            i += 0 if tex[i] == "=" else 6
            start = i + 1
        i += 1
    return [p.strip() for p in out + [tex[start:]]]


def false_line(tex: str) -> str:
    """What is false in the line ("" when nothing is, or when it cannot be judged)."""
    import sympy as sp
    from sympy.parsing.latex import parse_latex
    if SKIP.search(tex) or len(tex) > 240:
        return ""
    known = []
    for piece in _pieces(TIMES.sub(r"\1 \\cdot (", SIZES.sub(" ", tex).replace("[", "(").replace("]", ")")).replace("\\dfrac", "\\frac").replace("\\tfrac", "\\frac")):
        try:
            e = parse_latex(re.sub(r"\\pi(?![A-Za-z])", r"\\zeta ", piece), backend="lark")
            assert isinstance(e, sp.Expr) and not e.atoms(sp.core.function.AppliedUndef)
            e = e.subs({sp.Symbol("zeta"): sp.pi, sp.Symbol("e"): sp.E})
            known.append((piece, e))
        except Exception:
            known.append((piece, None))
    for (a, x), (b, y) in zip(known, known[1:]):
        if x is None or y is None or x.free_symbols != y.free_symbols:
            continue
        if x.free_symbols and not (x.atoms(sp.Integral, sp.Sum, sp.Limit) or y.atoms(sp.Integral, sp.Sum, sp.Limit)):
            continue                    # with unknowns and nothing worked out: an equation, true for some values only
        names = sorted(x.free_symbols, key=str)
        try:
            off = 0
            for p in POINTS:
                at = {s: p + 0.11 * k for k, s in enumerate(names)}
                u, v = complex(x.subs(at).evalf(10)), complex(y.subs(at).evalf(10))
                off += abs(u - v) > CLOSE * max(abs(u), abs(v), 1e-9)
            if off == len(POINTS):
                return f"{a} is not {b}" + (f"; it is {sp.latex(sp.nsimplify(sp.simplify(x.doit())))}" if x.atoms(sp.Integral, sp.Sum) else f" but {complex(x.evalf(6)).real:g}" if not names else "")
        except Exception:
            continue
    return ""


def false_lines(texs: List[str], timeout: int = 600) -> Dict[int, str]:
    """{index: what is false}. Runs on its own: a formula the algebra system hangs on costs the rest of the lines, never the video."""
    todo = [t for t in dict.fromkeys(texs) if t not in _done]
    if not todo:
        return {n: _done[t] for n, t in enumerate(texs) if _done[t]}
    try:
        out = subprocess.run([sys.executable, "-m", "blogwriter.algebra"], input=json.dumps(todo), capture_output=True, text=True,
                             encoding="utf-8", timeout=timeout).stdout
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout.decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else exc.stdout or ""
    except OSError:
        return {}
    found = dict.fromkeys(range(len(todo)), "")
    for row in out.splitlines():
        try:
            n, why = json.loads(row)
            found[int(n)] = str(why)
        except (ValueError, TypeError):
            continue
    _done.update({todo[n]: why for n, why in found.items() if n < len(todo)})
    return {n: _done[t] for n, t in enumerate(texs) if _done[t]}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for n, line in enumerate(json.loads(sys.stdin.buffer.read().decode("utf-8"))):
        try:
            print(json.dumps([n, false_line(line)]), flush=True)
        except Exception:
            print(json.dumps([n, ""]), flush=True)
