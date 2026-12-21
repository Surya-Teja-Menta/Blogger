"""Molecules from their names, laid out in 2D by RDKit (BSD licence, the open-source cheminformatics toolkit): the "molecule"
picture (video/src/viz/chem.jsx) draws atoms and bonds from these exact structures, so a benzene ring is a ring of six
carbons with alternating double bonds, not a drawing of one. A name the table does not know is refused (never guessed), and
the diagram designer then draws the idea some other way. A SMILES string is the standard one-line way to write a structure."""
from typing import Dict, List, Optional

SMILES: Dict[str, str] = {
    "water": "O", "hydrogen": "[H][H]", "oxygen": "O=O", "nitrogen": "N#N", "carbon dioxide": "O=C=O", "carbon monoxide": "[C-]#[O+]",
    "ammonia": "N", "methane": "C", "ethane": "CC", "propane": "CCC", "butane": "CCCC", "ethene": "C=C", "ethylene": "C=C",
    "ethyne": "C#C", "acetylene": "C#C", "propene": "CC=C", "benzene": "c1ccccc1", "toluene": "Cc1ccccc1", "phenol": "Oc1ccccc1",
    "methanol": "CO", "ethanol": "CCO", "propanol": "CCCO", "isopropanol": "CC(C)O", "glycerol": "OCC(O)CO",
    "formaldehyde": "C=O", "acetaldehyde": "CC=O", "acetone": "CC(C)=O", "formic acid": "OC=O", "acetic acid": "CC(=O)O",
    "citric acid": "OC(=O)CC(O)(CC(O)=O)C(O)=O", "lactic acid": "CC(O)C(O)=O", "urea": "NC(N)=O", "glycine": "NCC(=O)O",
    "alanine": "CC(N)C(=O)O", "glucose": "OCC1OC(O)C(O)C(O)C1O", "fructose": "OCC1(O)OCC(O)C(O)C1O", "sucrose": "OCC1OC(CO)(OC2OC(CO)C(O)C(O)C2O)C(O)C1O",
    "aspirin": "CC(=O)Oc1ccccc1C(=O)O", "paracetamol": "CC(=O)Nc1ccc(O)cc1", "caffeine": "Cn1cnc2c1c(=O)n(C)c(=O)n2C",
    "ibuprofen": "CC(C)Cc1ccc(cc1)C(C)C(=O)O", "nicotine": "CN1CCCC1c1cccnc1", "dopamine": "NCCc1ccc(O)c(O)c1",
    "serotonin": "NCCc1c[nH]c2ccc(O)cc12", "adrenaline": "CNCC(O)c1ccc(O)c(O)c1", "cholesterol": "CC(C)CCCC(C)C1CCC2C1(CCC3C2CC=C4C3(CCC(C4)O)C)C",
    "hydrogen chloride": "Cl", "hydrochloric acid": "Cl", "sulfuric acid": "OS(O)(=O)=O", "nitric acid": "O[N+]([O-])=O",
    "hydrogen peroxide": "OO", "ozone": "[O-][O+]=O", "hydrogen sulfide": "S", "sulfur dioxide": "O=S=O", "chloroform": "ClC(Cl)Cl",
    "ethyl acetate": "CCOC(C)=O", "diethyl ether": "CCOCC", "cyclohexane": "C1CCCCC1", "naphthalene": "c1ccc2ccccc2c1",
    "vitamin c": "OCC(O)C1OC(=O)C(O)=C1O", "ascorbic acid": "OCC(O)C1OC(=O)C(O)=C1O", "co2": "O=C=O", "h2o": "O", "ch4": "C", "nh3": "N",
    "o2": "O=O", "n2": "N#N", "h2": "[H][H]", "hcl": "Cl", "c6h6": "c1ccccc1",
}


def lookup(name: str) -> Optional[str]:
    """The SMILES of a molecule by its common name or formula, or None."""
    return SMILES.get(" ".join(str(name).lower().replace("-", " ").split()))


def layout(name: str) -> Optional[dict]:
    """{"atoms": [[symbol, x, y], ...], "bonds": [[i, j, order], ...]} with the coordinates centred and scaled to fit [-1, 1]
    (hydrogens on carbon are left implicit, as chemists draw them), or None when the name is unknown or RDKit is missing."""
    smi = lookup(name)
    if smi is None:
        return None
    try:
        from rdkit import Chem
        from rdkit.Chem import AllChem
    except ImportError:
        return None
    mol = Chem.MolFromSmiles(smi)
    if mol is None or mol.GetNumAtoms() == 0:
        return None
    if mol.GetNumAtoms() == 1:
        return {"atoms": [[mol.GetAtomWithIdx(0).GetSymbol(), 0.0, 0.0]], "bonds": [], "hs": [mol.GetAtomWithIdx(0).GetTotalNumHs()]}
    AllChem.Compute2DCoords(mol)
    conf = mol.GetConformer()
    xs, ys = [conf.GetAtomPosition(i).x for i in range(mol.GetNumAtoms())], [conf.GetAtomPosition(i).y for i in range(mol.GetNumAtoms())]
    cx, cy, span = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, max(max(xs) - min(xs), max(ys) - min(ys), 1e-6)
    atoms = [[a.GetSymbol(), round((xs[i] - cx) / span * 2, 4), round(-(ys[i] - cy) / span * 2, 4)] for i, a in enumerate(mol.GetAtoms())]
    bonds: List[list] = [[b.GetBeginAtomIdx(), b.GetEndAtomIdx(), 3 if b.GetBondTypeAsDouble() == 3 else 2 if b.GetBondTypeAsDouble() in (2.0,) else 1.5 if b.GetBondTypeAsDouble() == 1.5 else 1]
                         for b in mol.GetBonds()]
    return {"atoms": atoms, "bonds": bonds, "hs": [a.GetTotalNumHs() for a in mol.GetAtoms()]}


# ---------------------------------------------------------------------------------------------------------------------
# Elements: the periodic table, electron configurations and valence, from RDKit's element data and the aufbau rules
# (with the real exceptions such as chromium and copper). Used by the periodic, atom, orbital and bond pictures.
# ---------------------------------------------------------------------------------------------------------------------
PERIOD_END = (2, 10, 18, 36, 54, 86, 118)
ORDER = ("1s", "2s", "2p", "3s", "3p", "4s", "3d", "4p", "5s", "4d", "5p", "6s", "4f", "5d", "6p", "7s", "5f", "6d", "7p")
CAP = {"s": 2, "p": 6, "d": 10, "f": 14}
# ground states that break the filling order: Z -> [(from subshell, to subshell, electrons moved)]
EXCEPT = {24: [("4s", "3d", 1)], 29: [("4s", "3d", 1)], 41: [("5s", "4d", 1)], 42: [("5s", "4d", 1)], 44: [("5s", "4d", 1)],
          45: [("5s", "4d", 1)], 46: [("5s", "4d", 2)], 47: [("5s", "4d", 1)], 57: [("4f", "5d", 1)], 58: [("4f", "5d", 1)],
          64: [("4f", "5d", 1)], 78: [("6s", "5d", 1)], 79: [("6s", "5d", 1)], 89: [("5f", "6d", 1)], 90: [("5f", "6d", 2)],
          91: [("5f", "6d", 1)], 92: [("5f", "6d", 1)], 93: [("5f", "6d", 1)], 96: [("5f", "6d", 1)]}
KIND = {**{z: "alkali metal" for z in (3, 11, 19, 37, 55, 87)}, **{z: "alkaline earth" for z in (4, 12, 20, 38, 56, 88)},
        **{z: "noble gas" for z in (2, 10, 18, 36, 54, 86, 118)}, **{z: "halogen" for z in (9, 17, 35, 53, 85, 117)},
        **{z: "metalloid" for z in (5, 14, 32, 33, 51, 52)}, **{z: "nonmetal" for z in (1, 6, 7, 8, 15, 16, 34)},
        **{z: "lanthanide" for z in range(57, 72)}, **{z: "actinide" for z in range(89, 104)},
        **{z: "transition metal" for r in ((21, 31), (39, 49), (72, 81), (104, 113)) for z in range(*r)}}


def place(z: int) -> tuple:
    """(period, group) of element z in the standard table; lanthanides and actinides get group 0 (drawn in their own rows)."""
    period = next(i + 1 for i, e in enumerate(PERIOD_END) if z <= e)
    start = (0,) + PERIOD_END
    k = z - start[period - 1] - 1
    if period == 1:
        return period, 1 if z == 1 else 18
    if period <= 3:
        return period, k + 1 if k < 2 else k + 11
    if period <= 5:
        return period, k + 1
    if 2 <= k <= 16:
        return period, 0
    return period, k + 1 if k < 2 else k - 13


def config(z: int) -> List[list]:
    """The ground-state electron configuration [[subshell, electrons], ...] in filling order."""
    filled, left = {}, z
    for sub in ORDER:
        if left <= 0:
            break
        filled[sub] = min(CAP[sub[1]], left)
        left -= filled[sub]
    for a, b, n in EXCEPT.get(z, []):
        filled[a] = filled.get(a, 0) - n
        filled[b] = filled.get(b, 0) + n
    return [[s, n] for s, n in sorted(filled.items(), key=lambda x: (int(x[0][0]), "spdf".index(x[0][1]))) if n > 0]


def shells(z: int) -> List[int]:
    out = [0] * 7
    for sub, n in config(z):
        out[int(sub[0]) - 1] += n
    return [n for n in out if n]


def valence(z: int) -> int:
    """Outer (bonding) electrons of a main-group element: 1-8 (helium 2); transition metals report their outer s electrons."""
    g = place(z)[1]
    if z == 2:
        return 2
    return g if g in (1, 2) else g - 10 if 13 <= g <= 18 else (shells(z)[-1] if shells(z) else 0)


SPELLINGS = {"aluminum": "aluminium", "aluminium": "aluminum", "sulphur": "sulfur", "sulfur": "sulphur", "caesium": "cesium",
             "cesium": "caesium"}      # either spelling finds the element, whichever RDKit uses


def element(name: str) -> Optional[dict]:
    """An element by symbol ("Na"), name ("sodium") or atomic number, with its place and data; None if unknown."""
    try:
        from rdkit import Chem
    except ImportError:
        return None
    pt = Chem.GetPeriodicTable()
    s = str(name).strip()
    names = {pt.GetElementName(i).lower(): i for i in range(1, 119)}
    names.update({k: names[v] for k, v in SPELLINGS.items() if v in names})
    syms = {pt.GetElementSymbol(i): i for i in range(1, 119)}
    z = int(s) if s.isdigit() else syms.get(s) or syms.get(s.capitalize()) or names.get(s.lower(), 0)
    if not 1 <= z <= 118:
        return None
    period, group = place(z)
    return {"z": z, "sym": pt.GetElementSymbol(z), "name": pt.GetElementName(z), "period": period, "group": group,
            "kind": KIND.get(z, "post-transition metal"), "mass": round(pt.GetAtomicWeight(z), 3), "radius": pt.GetRcovalent(z),
            "config": config(z), "shells": shells(z), "valence": valence(z)}


def table() -> List[list]:
    """All 118 elements as [symbol, name, period, group, kind, mass, covalent radius] for the periodic table picture."""
    out = []
    for z in range(1, 119):
        e = element(str(z))
        if e:
            out.append([e["sym"], e["name"], e["period"], e["group"], e["kind"], e["mass"], e["radius"]])
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Equations: formulas parsed and the equation balanced exactly (the smallest whole numbers that keep every atom)
# ---------------------------------------------------------------------------------------------------------------------
def atoms_of(formula: str) -> Optional[Dict[str, int]]:
    """'Ca(OH)2' -> {'Ca': 1, 'O': 2, 'H': 2}; states like (aq) and charges are ignored; None if it cannot be read."""
    import re
    f = re.sub(r"\((aq|s|l|g)\)$", "", formula.strip())
    if not f or not re.fullmatch(r"[A-Za-z0-9()\[\]·.]+", f):
        return None
    stack: List[Dict[str, int]] = [{}]
    for tok in re.findall(r"[A-Z][a-z]?|\d+|[()\[\]]", f):
        if tok in "([":
            stack.append({})
        elif tok in ")]":
            if len(stack) < 2:
                return None
            top = stack.pop()
            stack[-1]["__group__"] = top           # multiplied by the number that follows, if any
            for k, v in top.items():
                stack[-1][k] = stack[-1].get(k, 0) + v
        elif tok.isdigit():
            n = int(tok)
            cur = stack[-1]
            grp = cur.pop("__group__", None)
            last = cur.get("__last__")
            if grp is not None:
                for k, v in grp.items():
                    cur[k] = cur.get(k, 0) + v * (n - 1)
            elif last:
                cur[last] = cur.get(last, 0) + n - 1
        else:
            cur = stack[-1]
            cur.pop("__group__", None)
            cur[tok] = cur.get(tok, 0) + 1
            cur["__last__"] = tok
    if len(stack) != 1:
        return None
    out = {k: v for k, v in stack[0].items() if not k.startswith("__")}
    known = element("H") is not None
    if known and any(element(k) is None for k in out):
        return None
    return out or None


def balance(equation: str) -> Optional[dict]:
    """'CH4 + O2 -> CO2 + H2O' -> {"left": [[coef, formula, atoms]...], "right": [...]} with the smallest whole numbers, or None
    when it cannot be balanced (or read)."""
    import re
    from fractions import Fraction
    from math import gcd
    parts = re.split(r"\s*(?:->|→|=|⟶)\s*", equation.strip())
    if len(parts) != 2:
        return None
    sides = [[s.strip() for s in re.split(r"\s+\+\s+", p) if s.strip()] for p in parts]
    sides = [[re.sub(r"^\d+\s*", "", s) for s in side] for side in sides]          # given coefficients are recomputed
    species = sides[0] + sides[1]
    comp = [atoms_of(s) for s in species]
    if not sides[0] or not sides[1] or any(c is None for c in comp) or len(species) > 8:
        return None
    els = sorted({k for c in comp for k in c})
    n = len(species)
    rows = [[Fraction(c.get(el, 0) * (1 if j < len(sides[0]) else -1)) for j, c in enumerate(comp)] for el in els]
    # reduced row echelon form, then the null space must be one-dimensional with all parts of one sign
    piv, r = [], 0
    for c in range(n):
        p = next((i for i in range(r, len(rows)) if rows[i][c] != 0), None)
        if p is None:
            continue
        rows[r], rows[p] = rows[p], rows[r]
        rows[r] = [v / rows[r][c] for v in rows[r]]
        for i in range(len(rows)):
            if i != r and rows[i][c] != 0:
                rows[i] = [a - rows[i][c] * b for a, b in zip(rows[i], rows[r])]
        piv.append(c)
        r += 1
    free = [c for c in range(n) if c not in piv]
    if len(free) != 1:
        return None
    x = [Fraction(0)] * n
    x[free[0]] = Fraction(1)
    for i, c in enumerate(piv):
        x[c] = -rows[i][free[0]]
    if any(v <= 0 for v in x) and any(v >= 0 for v in x):
        return None
    lcm = 1
    for v in x:
        lcm = lcm * v.denominator // gcd(lcm, v.denominator)
    ints = [abs(int(v * lcm)) for v in x]
    g = 0
    for v in ints:
        g = gcd(g, v)
    ints = [v // g for v in ints]
    k = len(sides[0])
    return {"left": [[ints[j], species[j], comp[j]] for j in range(k)], "right": [[ints[j], species[j], comp[j]] for j in range(k, n)]}


def embed3d(name: str) -> Optional[dict]:
    """A molecule in 3D: {"atoms": [[symbol, x, y, z], ...], "bonds": [[i, j, order], ...]} with hydrogens, its shape from
    RDKit's force field, centred and scaled to fit a unit sphere; None if unknown."""
    smi = lookup(name)
    if smi is None:
        return None
    try:
        from rdkit import Chem
        from rdkit.Chem import AllChem
    except ImportError:
        return None
    mol = Chem.AddHs(Chem.MolFromSmiles(smi))
    if mol is None or mol.GetNumAtoms() > 80 or AllChem.EmbedMolecule(mol, randomSeed=7) != 0:
        return None
    try:
        AllChem.MMFFOptimizeMolecule(mol)
    except Exception:          # noqa: BLE001 - an unoptimised shape is still the right connectivity
        pass
    conf = mol.GetConformer()
    pts = [conf.GetAtomPosition(i) for i in range(mol.GetNumAtoms())]
    cx, cy, cz = (sum(p.x for p in pts) / len(pts), sum(p.y for p in pts) / len(pts), sum(p.z for p in pts) / len(pts))
    span = max(max(((p.x - cx) ** 2 + (p.y - cy) ** 2 + (p.z - cz) ** 2) ** 0.5 for p in pts), 0.5)
    atoms = [[a.GetSymbol(), round((pts[i].x - cx) / span, 4), round((pts[i].y - cy) / span, 4), round((pts[i].z - cz) / span, 4)]
             for i, a in enumerate(mol.GetAtoms())]
    bonds = [[b.GetBeginAtomIdx(), b.GetEndAtomIdx(), b.GetBondTypeAsDouble()] for b in mol.GetBonds()]
    return {"atoms": atoms, "bonds": bonds}
