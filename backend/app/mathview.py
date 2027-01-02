"""The math behind every number (visual standard rule 16; conventions note v1.3, section 8).

Every result of a run is written as a named formula whose groups are all wrapped in parentheses (the outer and the
redundant ones too, every name and number in its own), so a reader never has to remember operator order. Each formula
is shown three ways from the same tree:

- on screen and in the PDF: plain-word names, then a line with this run's numbers in it and the result;
- in the XLSX: a live formula on code-style names, shown at the screen's decimals;
- as plain text, for tests.

Each result is the figure the calculation produced, shown at the decimals the answer and the tables show it with
(Dec 23: one rounding rule, half up on the number as written, and one set of decimals per figure), so the math ends on
the number the answer shows. The next formula uses that figure; its numbers line writes each value with as many more
decimals as working the line by hand needs to land on the result it writes, so anyone can redo the chain by hand. The
tests hold every formula, worked at full precision, to the calculation's own figure.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from app import threadmath as tm

SQ_M_PER_SQ_IN = 0.00064516
OZ_PER_SQ_YD_IN_G_PER_SQ_M = 33.906


# ---------------------------------------------------------------- the tree

@dataclass
class Q:
    """A named quantity: an input, a setting, a constant or an earlier result."""
    code: str
    label: str
    value: float
    decimals: int | None = None
    src: str = ""  # where an input comes from: "input:<name>", "setting:<name>" or "list"


@dataclass
class Term:
    kind: str  # "q", "group", "fn"
    op: str = ""
    terms: list = field(default_factory=list)
    q: Q | None = None


def _leaf(x) -> Term:
    if isinstance(x, Term):
        return x
    if isinstance(x, Q):
        return Term("q", q=x)
    raise TypeError(x)


def _group(op: str, terms) -> Term:
    if len(terms) < 2:
        raise ValueError(f"A {op} group needs two terms or more")
    return Term("group", op=op, terms=[_leaf(t) for t in terms])


def add(*t): return _group("+", t)
def sub(a, b): return _group("−", (a, b))
def mul(*t): return _group("×", t)
def div(a, b): return _group("÷", (a, b))
def round_up(t): return Term("fn", op="roundUp", terms=[_leaf(t)])
def larger(*t): return Term("fn", op="larger", terms=[_leaf(x) for x in t])


def shown(value: float, decimals: int | None) -> float:
    """Rounded as the XLSX's ROUND rounds it, a half away from zero (3,312.5 shows 3,313), so the screen, the PDF and a
    spreadsheet that recalculates agree. The number is taken at its shortest decimal form, as it is written."""
    if decimals is None or not math.isfinite(value):
        return value
    exact = Decimal(repr(value)).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)
    return float(exact)


def rounded(value: float, decimals: int | None) -> float:
    """How every shown number rounds (Dec 23): the value read to 15 significant digits, as a spreadsheet reads it, then
    half up. So 22.985 shows 22.99, and 55 h ÷ 8 computed as 6.874999999999999 shows 6.88, as worked by hand; the page,
    the math, the PDF, the CSV and a recalculated XLSX agree to the last digit shown. Display only: the picture's
    estimate keeps its own rounding (shown, above), which is part of its calculation."""
    if decimals is None or not math.isfinite(value):
        return value
    return float(Decimal(f"{value:.15g}").quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP))


def show_number(value: float, decimals: int | None = None) -> str:
    """As the page's showNumber: rounded to its decimals, no thousands separator, no trailing zeros."""
    if not math.isfinite(value):
        return "—"
    v = rounded(value, decimals)
    if float(v).is_integer():
        return str(int(v))
    text = f"{v:.{decimals if decimals is not None else 10}f}".rstrip("0").rstrip(".")
    return text


def evaluate(term: Term) -> float:
    """The term at full precision, from each quantity's own value."""
    if term.kind == "q":
        return term.q.value
    values = [evaluate(t) for t in term.terms]
    if term.kind == "fn":
        if term.op == "roundUp":
            return float(math.ceil(values[0] - 1e-9))
        return max(values) if term.op == "larger" else min(values)
    if term.op == "+":
        return sum(values)
    if term.op == "−":
        return values[0] - sum(values[1:])
    if term.op == "×":
        out = 1.0
        for v in values:
            out *= v
        return out
    out = values[0]
    for v in values[1:]:
        out /= v
    return out


FN_WORDS = {
    "en": {"roundUp": "round up of", "larger": "larger of"},
    "es": {"roundUp": "redondeo hacia arriba de", "larger": "el mayor de"},
}


def _written(q: Q, extra: int) -> int | None:
    """The decimals a value is written with in a numbers line: its own, plus `extra` when it is rounded at all."""
    return None if q.decimals is None else q.decimals + extra


def _as_written(term: Term, extra: int) -> Term:
    """The same tree with every value replaced by the number the numbers line writes for it."""
    if term.kind == "q":
        d = _written(term.q, extra)
        return Term("q", q=Q(term.q.code, term.q.label, rounded(term.q.value, d), d, term.q.src))
    return Term(term.kind, op=term.op, terms=[_as_written(t, extra) for t in term.terms])


def _render(term: Term, lang: str, numbers: bool, extra: int = 0) -> list[dict]:
    if term.kind == "q":
        q = term.q
        return [{"type": "text", "text": "("},
                {"type": "number", "text": show_number(q.value, _written(q, extra))} if numbers
                else {"type": "name", "text": q.label},
                {"type": "text", "text": ")"}]
    inner = [_render(t, lang, numbers, extra) for t in term.terms]
    joiner = {"type": "text", "text": f" {term.op} " if term.kind == "group" else ", "}
    parts: list[dict] = [{"type": "text", "text": f"{FN_WORDS[lang][term.op]} (" if term.kind == "fn" else "("}]
    for i, p in enumerate(inner):
        if i:
            parts.append(dict(joiner))
        parts.extend(p)
    parts.append({"type": "text", "text": ")"})
    return parts


def _merge(parts: list[dict]) -> list[dict]:
    out: list[dict] = []
    for p in parts:
        if out and out[-1]["type"] == "text" and p["type"] == "text":
            out[-1] = {"type": "text", "text": out[-1]["text"] + p["text"]}
        else:
            out.append(dict(p))
    return out


XL_OPS = {"+": "+", "−": "-", "×": "*", "÷": "/"}


def excel(term: Term, names: dict[str, str]) -> str:
    """The same tree as a spreadsheet formula. A quantity with a code in `names` is a reference to that named cell;
    any other quantity is a constant written as its number."""
    if term.kind == "q":
        q = term.q
        return f"({names[q.code]})" if q.code in names else f"({show_number(q.value, q.decimals)})"
    inner = [excel(t, names) for t in term.terms]
    if term.kind == "fn":
        if term.op == "roundUp":
            return f"ROUNDUP(ROUND({inner[0]},9),0)"
        return f"MAX({','.join(inner)})"
    return "(" + XL_OPS[term.op].join(inner) + ")"


@dataclass
class Formula:
    code: str
    label: str
    term: Term
    decimals: int | None
    unit: str
    exact: float  # what the calculation itself produced, before any rounding
    value: float = 0.0
    computed: float = 0.0  # the formula worked out at full precision; the tests hold it equal to `exact`

    def __post_init__(self):
        # The result is the calculation's own figure, so the math ends on the number the answer and the tables show
        # (Dec 23); the numbers line writes its values with as many more decimals as working it by hand needs.
        self.computed = evaluate(self.term)
        self.value = self.exact if self.exact is not None and math.isfinite(self.exact) else self.computed
        if show_number(self.value, self.decimals) == "1":  # "1 cut piece", "1 corte", not "1 cortes"
            self.unit = ONE.get(self.unit, self.unit)

    @property
    def extra(self) -> int:
        """How many more decimals the numbers line gives its values, so that working the line by hand from the numbers
        it writes lands on the result it writes, to the last digit (at most 6 more)."""
        target = show_number(self.value, self.decimals)
        for extra in range(0, 7):
            try:
                by_hand = evaluate(_as_written(self.term, extra))
            except ZeroDivisionError:
                continue
            if show_number(by_hand, self.decimals) == target:
                return extra
        return 6

    @property
    def result(self) -> Q:
        return Q(self.code, self.label, self.value, self.decimals)

    def parts(self, lang: str) -> dict:
        return {
            "code": self.code,
            "formula": _merge([{"type": "name", "text": self.label}, {"type": "text", "text": " = "},
                               *_render(self.term, lang, False)]),
            "values": _merge([{"type": "text", "text": "= "}, *_render(self.term, lang, True, self.extra),
                              {"type": "text", "text": " = "},
                              {"type": "number", "text": show_number(self.value, self.decimals)}]),
            "unit": self.unit,
            "value": self.value,
            "decimals": self.decimals,
            "exact": self.exact,
        }


def as_text(parts: list[dict]) -> str:
    return "".join(p["text"] for p in parts)


# ---------------------------------------------------------------- the words

# Plain-word names (English, Spanish). Code-style names are the keys.
N = {
    "stitches": ("Stitches per logo", "Puntadas por logo"),
    "item_stitches": ("Stitches in this thread item", "Puntadas de este hilo"),
    "logos": ("Logos per piece", "Logos por pieza"),
    "quantity": ("Order quantity", "Cantidad de la orden"),
    "colors": ("Colors", "Colores"),
    "trims": ("Trims", "Cortes de hilo"),
    "per_hoop": ("Pieces per hoop", "Piezas por bastidor"),
    "needle_mm": ("Needle thread per stitch (mm)", "Hilo de aguja por puntada (mm)"),
    "waste": ("Thread waste (%)", "Desperdicio de hilo (%)"),
    "tex": ("Thread tex", "Tex del hilo"),
    "cone_m": ("Cone length (m)", "Largo del cono (m)"),
    "mm_per_m": ("mm per m", "mm por m"),
    "pct": ("Percent", "Por ciento"),
    "one": ("One", "Uno"),
    "m_per_yd": ("m per yd", "m por yd"),
    "m_per_km": ("m per km; tex is g per km", "m por km; el tex es g por km"),
    "g_per_lb": ("g per lb", "g por lb"),
    "needle_m_piece": ("Needle thread per piece (m)", "Hilo de aguja por pieza (m)"),
    "needle_m_order": ("Needle thread per order (m)", "Hilo de aguja por orden (m)"),
    "needle_yd_order": ("Needle thread per order (yd)", "Hilo de aguja por orden (yd)"),
    "needle_g_order": ("Needle thread per order (g)", "Hilo de aguja por orden (g)"),
    "needle_lb_order": ("Needle thread per order (lb)", "Hilo de aguja por orden (lb)"),
    "cones_exact": ("Cones, exact", "Conos, exacto"),
    "cones_up": ("Cones to buy", "Conos a comprar"),
    "cones_length": ("Cones by length", "Conos por longitud"),
    "cones_min": ("Cones to buy, at least one per color", "Conos a comprar, al menos uno por color"),
    "bobbin_mm": ("Bobbin thread per stitch (mm)", "Hilo de bobina por puntada (mm)"),
    "bobbin_waste": ("Bobbin thread waste (%)", "Desperdicio de hilo de bobina (%)"),
    "bobbin_tex": ("Bobbin thread tex", "Tex del hilo de bobina"),
    "bobbin_len": ("Bobbin length (m)", "Largo de la bobina (m)"),
    "bobbin_m_piece": ("Bobbin thread per piece (m)", "Hilo de bobina por pieza (m)"),
    "bobbin_m_order": ("Bobbin thread per order (m)", "Hilo de bobina por orden (m)"),
    "bobbin_yd_order": ("Bobbin thread per order (yd)", "Hilo de bobina por orden (yd)"),
    "bobbin_g_order": ("Bobbin thread per order (g)", "Hilo de bobina por orden (g)"),
    "bobbin_lb_order": ("Bobbin thread per order (lb)", "Hilo de bobina por orden (lb)"),
    "bobbins_exact": ("Bobbins, exact", "Bobinas, exacto"),
    "bobbins_up": ("Bobbins to buy", "Bobinas a comprar"),
    "bobbin_lasts": ("Stitches one bobbin lasts", "Puntadas que dura una bobina"),
    "bobbin_typed": ("Stitches one bobbin lasts, typed", "Puntadas que dura una bobina, escritas"),
    "hoop_len": ("Hoop length (in)", "Largo del bastidor (in)"),
    "hoop_wid": ("Hoop width (in)", "Ancho del bastidor (in)"),
    "margin": ("Cut margin per side (in)", "Margen de corte por lado (in)"),
    "two": ("Two sides", "Dos lados"),
    "cut_len": ("Cut length (in)", "Largo del corte (in)"),
    "cut_wid": ("Cut width (in)", "Ancho del corte (in)"),
    "layers": ("Layers", "Capas"),
    "pieces_garment": ("Cut pieces per garment", "Cortes por prenda"),
    "mat_waste": ("Waste (%)", "Desperdicio (%)"),
    "sheets_exact": ("Sheets, exact", "Hojas, exacto"),
    "sheets_up": ("Sheets to buy", "Hojas a comprar"),
    "sheet_len": ("Sheet length (in)", "Largo de la hoja (in)"),
    "sheet_wid": ("Sheet width (in)", "Ancho de la hoja (in)"),
    "sqm_per_sqin": ("m² per in²", "m² por in²"),
    "sheet_area": ("Sheet area (m²)", "Área de la hoja (m²)"),
    "area_used": ("Area used per order (m²)", "Área usada por orden (m²)"),
    "basis": ("Basis weight (oz/yd²)", "Gramaje (oz/yd²)"),
    "g_per_oz": ("g/m² per oz/yd²", "g/m² por oz/yd²"),
    "mat_grams": ("Weight per order (g)", "Peso por orden (g)"),
    "across": ("Cuts across the roll", "Cortes a lo ancho del rollo"),
    "along": ("Cut along the roll (in)", "Corte a lo largo del rollo (in)"),
    "roll_in_piece": ("Roll length per cut piece (in)", "Largo de rollo por corte (in)"),
    "m_per_in": ("m per in", "m por in"),
    "roll_m_order": ("Roll length per order (m)", "Largo de rollo por orden (m)"),
    "roll_yd": ("Roll length (yd)", "Largo del rollo (yd)"),
    "rolls_exact": ("Rolls, exact", "Rollos, exacto"),
    "rolls_up": ("Rolls to buy", "Rollos a comprar"),
    "color_changes": ("Color changes", "Cambios de color"),
    "cc_s": ("Color change (s)", "Cambio de color (s)"),
    "trim_s": ("Trim (s)", "Corte de hilo (s)"),
    "hoop_s": ("Hoop change (s)", "Cambio de bastidor (s)"),
    "events_s": ("Events per cycle (s)", "Eventos por ciclo (s)"),
    "bobbin_changes": ("Bobbin changes per cycle", "Cambios de bobina por ciclo"),
    "bobbin_change_s": ("Bobbin change (s)", "Cambio de bobina (s)"),
    "breaks": ("Thread breaks per cycle", "Roturas de hilo por ciclo"),
    "break_every": ("Stitches between thread breaks", "Puntadas entre roturas"),
    "break_s": ("Thread break (s)", "Rotura de hilo (s)"),
    "cone_changes": ("Cone changes per cycle", "Cambios de cono por ciclo"),
    "cone_change_s": ("Cone change (s)", "Cambio de cono (s)"),
    "optional_s": ("Optional events per cycle (s)", "Eventos opcionales por ciclo (s)"),
    "speed": ("Machine speed (stitches a minute)", "Velocidad de la máquina (puntadas por minuto)"),
    "running_pct": ("Average running speed (% of set speed)", "Velocidad media de trabajo (% de la velocidad fijada)"),
    "running_spm": ("Average running speed (stitches a minute)", "Velocidad media de trabajo (puntadas por minuto)"),
    "cycle_stitches": ("Stitches per cycle (every piece in the hoop)", "Puntadas por ciclo (cada pieza del bastidor)"),
    "cycle_trims": ("Trims per cycle", "Cortes de hilo por ciclo"),
    "sew_min": ("Sewing time per cycle (min)", "Tiempo de costura por ciclo (min)"),
    "s_per_min": ("Seconds per minute", "Segundos por minuto"),
    "cycle_min": ("Cycle (min)", "Ciclo (min)"),
    "heads": ("Heads", "Cabezas"),
    "min_piece": ("Machine minutes per piece", "Minutos de máquina por pieza"),
    "run_min_order": ("Machine minutes for the pieces", "Minutos de máquina para las piezas"),
    "setup_min": ("Setup per order (min)", "Preparación por orden (min)"),
    "run_min_available": ("Minutes to the due date left for the pieces", "Minutos hasta la entrega que quedan para las piezas"),
    "min_order": ("Machine minutes per order", "Minutos de máquina por orden"),
    "hours_order": ("Machine hours per order", "Horas de máquina por orden"),
    "min_per_hour": ("Minutes per hour", "Minutos por hora"),
    "pieces_hour": ("Pieces per machine hour", "Piezas por hora de máquina"),
    "hours_week": ("Machine hours per week", "Horas de máquina por semana"),
    "pieces_week": ("Pieces per week", "Piezas por semana"),
    "weeks_order": ("Weeks for the order", "Semanas para la orden"),
    "row_heads": ("Heads in the row", "Cabezas de la fila"),
    "row_min_piece": ("Machine minutes per piece in the row", "Minutos de máquina por pieza en la fila"),
    "row_pieces_week": ("Pieces per week in the row", "Piezas por semana en la fila"),
    "handling": ("Operator handling per piece (min)", "Manejo del operador por pieza (min)"),
    "hooping_flag": ("Single heads hooped on the machine (1 yes, 0 on spare frames)",
                     "Cabeza sencilla embastada en la máquina (1 sí, 0 en bastidores de repuesto)"),
    "zero": ("Zero", "Cero"),
    "two_n": ("Two", "Dos"),
    "single_head": ("Single head (1 yes, 0 no)", "Cabeza sencilla (1 sí, 0 no)"),
    "on_machine": ("Hooped on the machine (1 yes, 0 on spare frames)",
                   "Embastada en la máquina (1 sí, 0 en bastidores de repuesto)"),
    "per_operator": ("Heads per operator", "Cabezas por operador"),
    "head_min_machine": ("Head minutes per piece, machine side", "Minutos por cabeza por pieza, lado máquina"),
    "head_min_operator": ("Head minutes per piece, operator side", "Minutos por cabeza por pieza, lado operador"),
    "head_min": ("Head minutes per piece", "Minutos por cabeza por pieza"),
    "operators": ("Operators on this machine", "Operadores en esta máquina"),
    "people_needed": ("People needed", "Personas necesarias"),
    "op_pieces_hour": ("Pieces per operator hour", "Piezas por hora de operador"),
    "op_pieces_week": ("Pieces per operator per week", "Piezas por operador por semana"),
    "op_hours_order": ("Operator hours per order", "Horas de operador por orden"),
    "row_operators": ("Operators in the row", "Operadores de la fila"),
    "head_wait": ("Head waiting per piece (min)", "Espera de la cabeza por pieza (min)"),
    "head_pieces_hour": ("Pieces per hour, per head", "Piezas por hora, por cabeza"),
    "shift_h": ("Shift length (h)", "Duración del turno (h)"),
    "head_pieces_shift": ("Pieces per shift, per head", "Piezas por turno, por cabeza"),
    "op_pieces_shift": ("Pieces per shift, per operator", "Piezas por turno, por operador"),
    "job_pieces_shift": ("Pieces per shift, whole job", "Piezas por turno, todo el trabajo"),
    "shifts_order": ("Shifts for the order", "Turnos para la orden"),
    "days_left": ("Days to the due date", "Días a la fecha de entrega"),
    "days_week": ("Days per week", "Días por semana"),
    "hours_available": ("Machine hours to the due date", "Horas de máquina a la fecha de entrega"),
    "hours_spare": ("Hours to spare (short when below 0)", "Horas de sobra (faltan si es menor que 0)"),
    "heads_due_exact": ("Heads to finish by the due date, exact", "Cabezas para terminar a la fecha, exacto"),
    "heads_due": ("Heads to finish by the due date", "Cabezas para terminar a la fecha"),
    "operators_due": ("Operators for those heads", "Operadores para esas cabezas"),
    "people_due": ("People to finish by the due date", "Personas para terminar a la fecha"),
    "pic_width_typed": ("Logo width, typed (mm)", "Ancho del logo, escrito (mm)"),
    "pic_height_typed": ("Logo height, typed (mm)", "Alto del logo, escrito (mm)"),
    "pic_width_px": ("Logo width in the picture (pixels)", "Ancho del logo en la imagen (píxeles)"),
    "pic_height_px": ("Logo height in the picture (pixels)", "Alto del logo en la imagen (píxeles)"),
    "pic_scale": ("Millimetres per pixel", "Milímetros por píxel"),
    "pic_pixels": ("Pixels", "Píxeles"),
    "pic_edges": ("Pixel edges on the outline", "Bordes de píxel en el contorno"),
    "pic_area": ("Area (mm²)", "Área (mm²)"),
    "pic_outline": ("Outline (mm)", "Contorno (mm)"),
    "pic_stroke": ("Average stroke width (mm)", "Ancho promedio del trazo (mm)"),
    "line_max": ("Widest running line (mm)", "Línea corrida más ancha (mm)"),
    "satin_max": ("Widest satin column (mm)", "Columna de satín más ancha (mm)"),
    "blend": ("Blend around each width limit (%)", "Mezcla alrededor de cada límite de ancho (%)"),
    "line_satin_from": ("Running line to satin blend, from (mm)", "Mezcla de línea corrida a satín, desde (mm)"),
    "line_satin_to": ("Running line to satin blend, to (mm)", "Mezcla de línea corrida a satín, hasta (mm)"),
    "satin_fill_from": ("Satin to fill blend, from (mm)", "Mezcla de satín a relleno, desde (mm)"),
    "satin_fill_to": ("Satin to fill blend, to (mm)", "Mezcla de satín a relleno, hasta (mm)"),
    "pic_share": ("Share of the wider type", "Parte del tipo más ancho"),
    "mm2_per_cm2": ("mm² per cm²", "mm² por cm²"),
    "mm_per_cm": ("mm per cm", "mm por cm"),
    "fill_low": ("Fill density, low (stitches per cm²)", "Densidad de relleno, baja (puntadas por cm²)"),
    "fill_high": ("Fill density, high (stitches per cm²)", "Densidad de relleno, alta (puntadas por cm²)"),
    "satin_low": ("Satin density, low (stitches per cm)", "Densidad de satín, baja (puntadas por cm)"),
    "satin_high": ("Satin density, high (stitches per cm)", "Densidad de satín, alta (puntadas por cm)"),
    "line_low": ("Running line density, low (stitches per cm)", "Densidad de línea corrida, baja (puntadas por cm)"),
    "line_high": ("Running line density, high (stitches per cm)", "Densidad de línea corrida, alta (puntadas por cm)"),
    "pic_low": ("Stitches, low", "Puntadas, mínimo"),
    "pic_high": ("Stitches, high", "Puntadas, máximo"),
    "pic_low_total": ("Stitches for the whole logo, low", "Puntadas de todo el logo, mínimo"),
    "pic_high_total": ("Stitches for the whole logo, high", "Puntadas de todo el logo, máximo"),
    "pic_middle": ("Middle of the range (stitches)", "Punto medio del rango (puntadas)"),
    "cone_price": ("Cone price", "Precio del cono"),
    "cones_piece": ("Cones per piece", "Conos por pieza"),
    "cost_piece": ("Thread cost per piece", "Costo de hilo por pieza"),
    "cost_order": ("Thread cost per order", "Costo de hilo por orden"),
    "cost_order_up": ("Thread cost on cones to buy", "Costo de hilo en conos a comprar"),
}

STEPS = {
    "picture": ("Stitches estimated from the picture", "Puntadas estimadas desde la imagen"),
    "needle": ("Needle thread", "Hilo de aguja"),
    "bobbin": ("Bobbin thread", "Hilo de bobina"),
    "backing": ("Backing", "Entretela"),
    "topping": ("Topping", "Cubridor"),
    "machine": ("Machine time", "Tiempo de máquina"),
    "capacity": ("Capacity", "Capacidad"),
    "operators": ("People", "Personas"),
    "heads": ("Heads compared", "Cabezas comparadas"),
    "rate": ("Rate per head, per operator and for the whole job", "Ritmo por cabeza, por operador y del trabajo"),
    "due": ("The due date", "La fecha de entrega"),
    "cost": ("Thread cost", "Costo de hilo"),
}

# A line a step shows when part of it was not recorded (owner, D6, Dec 23).
NOTES = {
    "no_shift": ("Shift length: not recorded, so the pieces per shift and the shifts for the order are not recorded",
                 "Duración del turno: no registrado, así que las piezas por turno y los turnos para la orden no "
                 "están registrados"),
}

UNITS = {
    "m": ("m", "m"), "yd": ("yd", "yd"), "g": ("g", "g"), "lb": ("lb", "lb"), "in": ("in", "in"),
    "m2": ("m²", "m²"), "cones": ("cones", "conos"), "bobbins": ("bobbins", "bobinas"), "sheets": ("sheets", "hojas"),
    "rolls": ("rolls", "rollos"), "s": ("s", "s"), "min": ("min", "min"), "h": ("h", "h"),
    "pieces": ("pieces", "piezas"), "weeks": ("weeks", "semanas"), "stitches": ("stitches", "puntadas"), "": ("", ""),
    "pieces_h": ("pieces per hour", "piezas por hora"), "pieces_wk": ("pieces per week", "piezas por semana"),
    "pieces_sh": ("pieces per shift", "piezas por turno"), "shifts": ("shifts", "turnos"), "days": ("days", "días"),
    "heads": ("heads", "cabezas"), "head": ("head", "cabeza"),
    "cuts": ("cut pieces", "cortes"),
    "operators": ("operators", "operadores"), "people": ("people", "personas"),
    "operator": ("operator", "operador"), "person": ("person", "persona"),
    "mm": ("mm", "mm"), "mm2": ("mm²", "mm²"), "mm_px": ("mm per pixel", "mm por píxel"),
}

# A picture region's type, as its name reads in the math (app.picture.TYPES).
REGION_WORDS = {
    "en": {"region": "region", "fill": "fill", "satin": "satin", "line": "running line", "ignore": "left out",
           "line_satin": "running line to satin", "satin_fill": "satin to fill"},
    "es": {"region": "región", "fill": "relleno", "satin": "satín", "line": "línea corrida", "ignore": "sin contar",
           "line_satin": "línea corrida a satín", "satin_fill": "satín a relleno"},
}


def region_kind(lang: str, kind: str, share: float | None) -> str:
    """A region's type in words; a blend adds its share of the wider type ("running line to satin, 34% satin")."""
    w = REGION_WORDS[lang]
    if share is None or kind not in ("line_satin", "satin_fill"):
        return w[kind]
    wider = "satin" if kind == "line_satin" else "fill"
    return f"{w[kind]}, {show_number(100 * share, 2)}% {w[wider]}"


# A unit after a result of exactly 1 reads in the singular, in both languages.
ONE = {"cones": "cone", "conos": "cono", "bobbins": "bobbin", "bobinas": "bobina", "sheets": "sheet", "hojas": "hoja",
       "rolls": "roll", "rollos": "rollo", "pieces": "piece", "piezas": "pieza", "weeks": "week", "semanas": "semana",
       "stitches": "stitch", "puntadas": "puntada", "shifts": "shift", "turnos": "turno", "days": "day", "días": "día",
       "heads": "head", "cabezas": "cabeza", "cut pieces": "cut piece", "cortes": "corte",
       "operators": "operator", "operadores": "operador", "people": "person", "personas": "persona"}


class Builder:
    """Collects the steps of one run. `L` gives a plain-word name; suffix tells items apart."""

    def __init__(self, lang: str):
        self.lang = lang
        self.i = 0 if lang == "en" else 1
        self.steps: list[dict] = []
        self.inputs: dict[str, Q] = {}

    def name(self, key: str, suffix: str = "") -> str:
        base = N[key][self.i]
        if not suffix:
            return base
        # "Needle thread per piece (m)" + "Thread item 1" -> "Needle thread per piece, Thread item 1 (m)"
        if base.endswith(")") and " (" in base:
            head, tail = base.rsplit(" (", 1)
            return f"{head}, {suffix} ({tail}"
        return f"{base}, {suffix}"

    def q(self, key: str, value: float, decimals: int | None = None, suffix: str = "", code_suffix: str = "",
          constant: bool = False, src: str = "") -> Q:
        code = key + code_suffix
        quantity = Q(code, self.name(key, suffix), float(value), decimals, src)
        if not constant:
            self.inputs.setdefault(code, quantity)
        return quantity

    def f(self, key: str, term: Term, decimals: int | None, unit: str, exact: float, suffix: str = "",
          code_suffix: str = "") -> Formula:
        return Formula(key + code_suffix, self.name(key, suffix), term, decimals, UNITS[unit][self.i], exact)

    def step(self, key: str, formulas: list[Formula], result: Formula, note: str = ""):
        self.steps.append({"key": key, "title": STEPS[key][self.i], "formulas": formulas, "result": result,
                           "note": NOTES[note][self.i] if note else ""})


def build(view: dict, lang: str, units: str) -> Builder:
    """Every result of one run as named formulas, in the order the calculation works them out."""
    out = view["output"]
    iu = out["inputs_used"]
    values = view["settings_values"]
    lists = view["lists"]
    us = units != "metric"
    b = Builder(lang)
    C = lambda key, v: b.q(key, v, constant=True)  # noqa: E731  a constant written as its number

    qty = b.q("quantity", iu["quantity"], 0, src="input:quantity")
    logos = b.q("logos", iu["logos"], 0, src="input:logos")
    stitches = b.q("stitches", iu["stitches"], 0, src="input:stitches")
    needle_mm = b.q("needle_mm", values["needle_mm_per_stitch"], src="setting:needle_mm_per_stitch")
    MM, PCT, ONE = C("mm_per_m", 1000), C("pct", 100), C("one", 1)
    KM = C("m_per_km", 1000)

    # 0. The stitch count estimated from the logo's picture, when one was used (app.picture.estimate).
    if out.get("picture") and iu.get("picture"):
        _picture_step(b, iu["picture"], out["picture"], values)

    # 1. Needle thread, per thread item
    n = out["needle"]
    many = len(n["items"]) > 1
    fs: list[Formula] = []
    cones_exact_r, cones_up_r, piece_m_r = [], [], []
    for k, item in enumerate(n["items"], start=1):
        sfx, cs = (item["name"], f"_{k}") if many else ("", "")
        st = b.q("item_stitches", item["stitches"], 0, sfx, cs, src="input:stitches_per_color") if many else stitches
        waste = b.q("waste", item["waste_percent"], None, sfx, cs, src="list")
        piece = b.f("needle_m_piece", mul(div(mul(st, logos, needle_mm), MM), add(ONE, div(waste, PCT))), 2, "m",
                    item["per_piece_m"], sfx, cs)
        order = b.f("needle_m_order", mul(piece.result, qty), 1, "m", item["per_order_m"], sfx, cs)
        fs += [piece, order]
        if us:
            fs.append(b.f("needle_yd_order", div(order.result, C("m_per_yd", tm.METERS_PER_YARD)), 1, "yd",
                          tm.yards_from_meters(item["per_order_m"]), sfx, cs))
        grams = b.f("needle_g_order", div(mul(order.result, b.q("tex", item["tex"], None, sfx, cs, src="list")), KM), 1, "g",
                    item["per_order_g"], sfx, cs)
        pounds = b.f("needle_lb_order", div(grams.result, C("g_per_lb", tm.GRAMS_PER_POUND)), 2, "lb",
                     item["per_order_lb"], sfx, cs)
        cone = b.q("cone_m", item["cone_length_m"], None, sfx, cs, src="list")
        exact = b.f("cones_exact", div(order.result, cone), 6, "cones", item["cones_exact"], sfx, cs)
        fs += [grams, pounds, exact]
        cones_exact_r.append(exact.result)
        piece_m_r.append((piece.result, cone))
        if n["counted_per_color"]:
            up = b.f("cones_up", round_up(exact.result), 0, "cones", item["cones_up"], sfx, cs)
            fs.append(up)
            cones_up_r.append(up.result)
    if many:
        total_exact = b.f("cones_exact", add(*cones_exact_r), 6, "cones", n["cones_exact"])
        fs.append(total_exact)
    else:
        total_exact = fs[-1] if not n["counted_per_color"] else fs[-2]
    if n["counted_per_color"]:
        cones_up = b.f("cones_up", add(*cones_up_r), 0, "cones", n["cones_up"]) if many else fs[-1]
        if many:
            fs.append(cones_up)
        result = cones_up
    else:
        # Rounded up by length alone; from Jan 1 it is named so, since the cones to buy are the line below it.
        cones_up = b.f("cones_up", round_up(total_exact.result), 0, "cones", n["cones_up"])
        if "cones_to_buy" in n:
            cones_up.label = b.name("cones_length")
        cones_min = b.f("cones_min", larger(cones_up.result, b.q("colors", iu.get("colors", 1), 0, src="input:colors")), 0, "cones",
                        n["cones_at_least_by_colors"])
        fs += [cones_up, cones_min]
        # With no per-color rows each color still needs its own cone, so what to buy is at least one per color
        # (owner, Jan 1); a result saved before then bought the length's cones.
        result = cones_min if "cones_to_buy" in n else cones_up
    to_buy = result
    b.step("needle", fs, result)

    # 2. Bobbin thread
    bo = out["bobbin"]
    bobbin_mm = b.q("bobbin_mm", values["bobbin_mm_per_stitch"], src="setting:bobbin_mm_per_stitch")
    bobbin_waste = b.q("bobbin_waste", values["bobbin_waste_percent"], src="setting:bobbin_waste_percent")
    bpiece = b.f("bobbin_m_piece", mul(div(mul(stitches, logos, bobbin_mm), MM), add(ONE, div(bobbin_waste, PCT))),
                 2, "m", bo["per_piece_m"])
    border = b.f("bobbin_m_order", mul(bpiece.result, qty), 2, "m", bo["per_order_m"])
    fs = [bpiece, border]
    if us:
        fs.append(b.f("bobbin_yd_order", div(border.result, C("m_per_yd", tm.METERS_PER_YARD)), 2, "yd",
                      tm.yards_from_meters(bo["per_order_m"])))
    bgrams = b.f("bobbin_g_order", div(mul(border.result, b.q("bobbin_tex", bo["tex"], src="setting:bobbin_tex")), KM), 1, "g", bo["per_order_g"])
    blen = b.q("bobbin_len", bo["length_m"], src="list")
    bexact = b.f("bobbins_exact", div(border.result, blen), 6, "bobbins", bo["per_order_each_exact"])
    bup = b.f("bobbins_up", round_up(bexact.result), 0, "bobbins", bo["per_order_each_up"])
    lasts = b.f("bobbin_lasts", div(blen, mul(div(bobbin_mm, MM), add(ONE, div(bobbin_waste, PCT)))), 0, "stitches",
                out["cross_check"]["bobbin_lasts_stitches"])
    fs += [bgrams, b.f("bobbin_lb_order", div(bgrams.result, C("g_per_lb", tm.GRAMS_PER_POUND)), 2, "lb",
                       bo["per_order_lb"]), bexact, bup, lasts]
    b.step("bobbin", fs, bup)

    # 3. Backing and topping
    hoop = next(h for h in lists["hoops"] if h["id"] == iu["hoop_id"])
    per_hoop = b.q("per_hoop", iu["pieces_per_hoop"], 0, src="input:pieces_per_hoop")
    margin = b.q("margin", values["cut_margin_in"], src="setting:cut_margin_in")
    for key in ("backing", "topping"):
        s = out.get(key)
        if not s:
            continue
        prefix = "stabilizer" if key == "backing" else "topping"
        cs = "_t" if key == "topping" else ""
        cut_len = b.f("cut_len", add(b.q("hoop_len", hoop["length_in"], src="list"), mul(C("two", 2), margin)), 2, "in",
                      s["cut_length_m"] / tm.METERS_PER_YARD * 36, code_suffix=cs)
        cut_wid = b.f("cut_wid", add(b.q("hoop_wid", hoop["width_in"], src="list"), mul(C("two", 2), margin)), 2, "in",
                      s["cut_width_m"] / tm.METERS_PER_YARD * 36, code_suffix=cs)
        if key == "backing":
            garment = b.f("pieces_garment", div(mul(b.q("layers", s["layers"], 0, src="input:layers"), logos), per_hoop), 9, "cuts",
                          s["pieces_per_garment"], code_suffix=cs)
        else:
            garment = b.f("pieces_garment", div(mul(b.q("layers", 1, 0, code_suffix=cs, src="input:topping"), logos), per_hoop), 9, "cuts",
                          s["pieces_per_garment"], code_suffix=cs)
        waste = b.q("mat_waste", s["waste_percent"], code_suffix=cs, src=f"setting:{prefix}_waste_percent")
        fs = [cut_len, cut_wid, garment]
        if s["supply"] == "sheet":
            exact = b.f("sheets_exact", mul(mul(garment.result, qty), add(ONE, div(waste, PCT))), 4, "sheets",
                        s["sheets_per_order_exact"], code_suffix=cs)
            up = b.f("sheets_up", round_up(exact.result), 0, "sheets", s["sheets_per_order_up"], code_suffix=cs)
            fs += [exact, up]
            if "grams_per_order" in s:
                area_sheet = b.f("sheet_area", mul(mul(b.q("sheet_len", values[f"{prefix}_sheet_length_in"], code_suffix=cs, src=f"setting:{prefix}_sheet_length_in"),
                                                        b.q("sheet_wid", values[f"{prefix}_sheet_width_in"], code_suffix=cs, src=f"setting:{prefix}_sheet_width_in")),
                                                    C("sqm_per_sqin", SQ_M_PER_SQ_IN)), 8, "m2", s["sheet_area_m2"],
                                 code_suffix=cs)
                used = b.f("area_used", mul(exact.result, area_sheet.result), 4, "m2", s["area_used_per_order_m2"],
                           code_suffix=cs)
                grams = b.f("mat_grams", mul(used.result, mul(b.q("basis", values[f"{prefix}_basis_weight"], code_suffix=cs, src=f"setting:{prefix}_basis_weight"),
                                                               C("g_per_oz", OZ_PER_SQ_YD_IN_G_PER_SQ_M))), 1, "g",
                            s["grams_per_order"], code_suffix=cs)
                fs += [area_sheet, used, grams]
        else:
            across = b.q("across", s["across"], 0, code_suffix=cs, src=f"setting:{prefix}_roll_width_in")
            along_in = s["roll_length_per_piece_m"] / tm.METERS_PER_YARD * 36 * s["across"]
            per_piece = b.f("roll_in_piece", div(b.q("along", along_in, 4, code_suffix=cs, src="list"), across), 2, "in",
                            s["roll_length_per_piece_m"] / tm.METERS_PER_YARD * 36, code_suffix=cs)
            order_m = b.f("roll_m_order", mul(mul(mul(per_piece.result, C("m_per_in", 0.0254)), garment.result, qty),
                                              add(ONE, div(waste, PCT))), 1, "m", s["roll_length_per_order_m"],
                          code_suffix=cs)
            exact = b.f("rolls_exact", div(order_m.result, mul(b.q("roll_yd", values[f"{prefix}_roll_length_yd"],
                                                                    code_suffix=cs, src=f"setting:{prefix}_roll_length_yd"), C("m_per_yd", tm.METERS_PER_YARD))),
                        4, "rolls", s["rolls_exact"], code_suffix=cs)
            up = b.f("rolls_up", round_up(exact.result), 0, "rolls", s["rolls_up"], code_suffix=cs)
            fs += [per_piece, order_m, exact, up]
        b.step(key, fs, up)

    # 4. Machine time
    m = out["machine"]
    colors = b.q("colors", iu.get("colors", 1), 0, src="input:colors")
    changes = b.f("color_changes", sub(colors, ONE), 0, "", m["color_changes"])
    op = out.get("operator")
    heads = b.q("heads", m["heads"], 0, src="list")
    # A result saved before Jan 1 sewed one logo per cycle at the set speed with no setup; its math stays as it was.
    gang = "cycle_stitches" in m
    trims_q = b.q("trims", iu["trims"], 0, src="input:trims")
    fs = [changes]
    if gang:
        # One cycle is one hoop: every piece in it is sewn and trimmed, while colors and the hoop change once.
        cycle_st = b.f("cycle_stitches", mul(stitches, per_hoop), 0, "stitches", m["cycle_stitches"])
        cycle_trims = b.f("cycle_trims", mul(trims_q, per_hoop), 0, "", iu["trims"] * iu["pieces_per_hoop"])
        fs += [cycle_st, cycle_trims]
        sewn, trims_r = cycle_st.result, cycle_trims.result
    else:
        sewn, trims_r = stitches, trims_q
    stops = add(mul(changes.result, b.q("cc_s", values["color_change_s"], src="setting:color_change_s")),
                mul(trims_r, b.q("trim_s", values["trim_s"], src="setting:trim_s")))
    hoop_s = b.q("hoop_s", values["hoop_change_s"], src="setting:hoop_change_s")
    if op:
        # Whether the head is hooped on the machine, written as arithmetic so the XLSX follows it when Heads changes:
        # a single head (larger of 0 and 2 − heads is 1 only for one head) where the setting says "on the machine".
        flag = b.q("hooping_flag", 1 if values.get("single_head_hooping") == "machine" else 0, 0,
                   src="setting:single_head_hooping")
        single = b.f("single_head", larger(C("zero", 0), sub(C("two_n", 2), heads)), 0, "",
                     1 if m["heads"] == 1 else 0)
        on_machine = b.f("on_machine", mul(single.result, flag), 0, "", 1 if op["hooping"] == "machine" else 0)
        fs += [single, on_machine]
        # Hooped on the machine, its hooping is in the operator's handling, so the hoop change leaves the cycle;
        # on spare frames, the hoop change stays as the frame change.
        events = b.f("events_s", add(stops, mul(hoop_s, sub(ONE, on_machine.result))), 4, "s", m["events_min"] * 60)
    else:
        events = b.f("events_s", add(stops, hoop_s), 4, "s", m["events_min"] * 60)
    fs.append(events)
    optional_r = []
    for e in m["optional_events"]:
        if e["event"] == "bobbin_change":
            typed = iu.get("bobbin_stitches")
            life = b.q("bobbin_typed", typed, 0, src="input:bobbin_stitches") if typed else lasts.result
            count = b.f("bobbin_changes", mul(div(sewn, life), heads) if gang else div(stitches, life), 6, "",
                        e["per_cycle"])
            sec = b.q("bobbin_change_s", values["bobbin_change_s"], src="setting:bobbin_change_s")
        elif e["event"] == "thread_break":
            every = b.q("break_every", values["thread_break_every_st"], src="setting:thread_break_every_st")
            count = b.f("breaks", div(mul(sewn, heads), every) if gang else div(stitches, every), 6, "", e["per_cycle"])
            sec = b.q("break_s", values["thread_break_s"], src="setting:thread_break_s")
        else:
            per_cone = [div(div(p, logos), cone) for p, cone in piece_m_r]
            cones_logo = add(*per_cone) if len(per_cone) > 1 else per_cone[0]
            count = b.f("cone_changes", mul(cones_logo, per_hoop, heads) if gang else cones_logo, 6, "", e["per_cycle"])
            sec = b.q("cone_change_s", values["cone_change_s"], src="setting:cone_change_s")
        fs.append(count)
        optional_r.append(mul(count.result, sec))
    if optional_r:
        opt = b.f("optional_s", add(*optional_r) if len(optional_r) > 1 else optional_r[0], 4, "s", m["optional_min"] * 60)
        fs.append(opt)
        all_events = add(events.result, opt.result)
    else:
        all_events = events.result
    speed = b.q("speed", m["speed_spm"], 0, src="list")
    if "running_speed_percent" in m:
        pct = b.q("running_pct", m["running_speed_percent"], src="setting:running_speed_percent")
        running = b.f("running_spm", mul(speed, div(pct, PCT)), 1, "", m["running_speed_spm"])
        fs.append(running)
        sew = b.f("sew_min", div(sewn, running.result), 2, "min", m["sew_min"])
    else:
        sew = b.f("sew_min", div(stitches, speed), 2, "min", m["sew_min"])
    cycle = b.f("cycle_min", add(sew.result, div(all_events, C("s_per_min", 60))), 2, "min", m["cycle_min"])
    fs += [sew, cycle]
    if op:
        # The operator model: each head's pace is the slower of the machine and the operator who serves it.
        handling = b.q("handling", op["handling_min"], src="setting:handling_min_per_piece")
        per_operator = b.q("per_operator", op["heads_per_operator"], 0, src="input:heads_per_operator")
        # The head stands still while it is handled only when it is hooped on the machine (1), not on frames (0).
        head_machine = b.f("head_min_machine", add(div(mul(cycle.result, logos), per_hoop), mul(handling, on_machine.result)),
                           3, "min", op["head_min_machine"])
        head_operator = b.f("head_min_operator", mul(handling, per_operator), 3, "min", op["head_min_operator"])
        head_pace = b.f("head_min", larger(head_machine.result, head_operator.result), 3, "min",
                        op["head_min_per_piece"])
        per_piece = b.f("min_piece", div(head_pace.result, heads), 3, "min", m["min_per_piece"])
        fs += [head_machine, head_operator, head_pace]
    else:
        per_piece = b.f("min_piece", div(mul(cycle.result, logos), mul(heads, per_hoop)), 3, "min", m["min_per_piece"])
    setup = None
    if "setup_min" in m:
        setup = b.q("setup_min", m["setup_min"], src="setting:setup_min_per_order")
        run_min = b.f("run_min_order", mul(per_piece.result, qty), 1, "min", m["run_min_per_order"])
        order_min = b.f("min_order", add(run_min.result, setup), 1, "min", m["min_per_order"])
        fs += [per_piece, run_min]
    else:
        order_min = b.f("min_order", mul(per_piece.result, qty), 1, "min", m["min_per_order"])
        fs += [per_piece]
    order_h = b.f("hours_order", div(order_min.result, C("min_per_hour", 60)), 2, "h", m["hours_per_order"])
    fs += [order_min, order_h]
    b.step("machine", fs, order_h)

    # 5. Capacity, in pieces; hours stay as the working detail
    c = out["capacity"]
    hours_week = b.q("hours_week", c["machine_hours_per_week"], src="setting:machine_hours_per_week")
    per_hour = b.f("pieces_hour", div(C("min_per_hour", 60), per_piece.result), 1, "pieces_h", c["pieces_per_machine_hour"])
    per_week = b.f("pieces_week", mul(per_hour.result, hours_week), 1, "pieces_wk", c["pieces_per_week"])
    weeks = b.f("weeks_order", div(order_h.result, hours_week), 2, "weeks", c["weeks_for_order"])
    b.step("capacity", [per_hour, per_week, weeks], per_week)

    # 5b. People: how many operators the machine needs, and what one operator makes
    if op:
        operators = b.f("operators", div(heads, per_operator), 2,
                        "operator" if op["operators_exact"] == 1 else "operators", op["operators_exact"])
        people = b.f("people_needed", round_up(operators.result), 0,
                     "person" if op["people_needed"] == 1 else "people", op["people_needed"])
        op_hour = b.f("op_pieces_hour", mul(div(C("min_per_hour", 60), head_pace.result), per_operator), 1, "pieces_h",
                      op["pieces_per_operator_hour"])
        op_week = b.f("op_pieces_week", mul(op_hour.result, hours_week), 1, "pieces_wk", op["pieces_per_operator_week"])
        # Heads over heads per operator as a group, not the operators shown above: their four decimals would carry
        # into the product (1 head at 6 heads per operator shows as 0.1667 operators).
        op_order = b.f("op_hours_order", mul(order_h.result, div(heads, per_operator)), 2, "h",
                       op["operator_hours_per_order"])
        people_fs = [operators, people, op_hour, op_week, op_order]
        # A result saved before the wait was worked out (Dec 20) did not record it, so its math leaves it out.
        if op.get("head_wait_min") is not None:
            people_fs.append(b.f("head_wait", sub(head_pace.result, head_machine.result), 2, "min", op["head_wait_min"]))
        b.step("operators", people_fs, people)

    # 6. Heads compared: every row is the same formula with its own number of heads; the last row is written out
    rows = out.get("head_comparison", [])
    if rows:
        last = rows[-1]
        row_heads = b.q("row_heads", last["heads"], 0, src="input:compare_heads")
        if op:
            row_min = b.f("row_min_piece", div(head_pace.result, row_heads), 3, "min", last["min_per_piece"])
        else:
            row_min = b.f("row_min_piece", div(mul(cycle.result, logos), mul(row_heads, per_hoop)), 3, "min",
                          last["min_per_piece"])
        row_week = b.f("row_pieces_week", mul(div(C("min_per_hour", 60), row_min.result), hours_week), 1, "pieces_wk",
                       last["pieces_per_week"])
        row_fs = [row_min, row_week]
        if op:
            row_fs.append(b.f("row_operators", div(row_heads, per_operator), 2,
                              "operator" if last["operators"] == 1 else "operators", last["operators"]))
        b.step("heads", row_fs, row_week)

    # 6b. Rate per hour and per shift: per head, per operator, then the whole job (owner, Dec 20). One head makes a
    # piece every head minutes; the whole job is the machine's pieces per hour above.
    rt = out["rate"]
    head_min_r = head_pace.result if op else None
    if op:
        head_hour = b.f("head_pieces_hour", div(C("min_per_hour", 60), head_min_r), 1, "pieces_h", rt["per_head_hour"])
    else:
        head_hour = b.f("head_pieces_hour", div(C("min_per_hour", 60), div(mul(cycle.result, logos), per_hoop)), 1,
                        "pieces_h", rt["per_head_hour"])
    rate_fs = [head_hour]
    # A result saved before the shift length existed (Dec 20) recorded none: its per-shift figures read "not
    # recorded" elsewhere and have no formula here (owner, D6, Dec 23).
    if rt["shift_hours"] is not None:
        shift = b.q("shift_h", values.get("shift_hours", rt["shift_hours"]), src="setting:shift_hours")
        rate_fs.append(b.f("head_pieces_shift", mul(head_hour.result, shift), 1, "pieces_sh", rt["per_head_shift"]))
        if op:
            rate_fs.append(b.f("op_pieces_shift", mul(op_hour.result, shift), 1, "pieces_sh",
                               rt["per_operator_shift"]))
        job_shift = b.f("job_pieces_shift", mul(per_hour.result, shift), 1, "pieces_sh", rt["per_job_shift"])
        shifts = b.f("shifts_order", div(order_h.result, shift), 2, "shifts", rt["shifts_for_order"])
        rate_fs += [job_shift, shifts]
    b.step("rate", rate_fs, head_hour, note="no_shift" if rt["shift_hours"] is None else "")

    # 6c. The due date: whether the order fits the machine hours left, and the heads (and people) that would make it
    due = out.get("due")
    if due:
        days = b.q("days_left", due["days_left"], 0, src="input:due_date")
        # The hours to the due date in one formula, so no rounded week count carries into them.
        available = b.f("hours_available", div(mul(days, hours_week), C("days_week", 7)), 2, "h",
                        due["hours_available"])
        spare = b.f("hours_spare", sub(available.result, order_h.result), 2, "h", due["hours_spare"])
        head_min_due = head_pace.result if op else div(mul(cycle.result, logos), per_hoop)
        due_fs = [available, spare]
        if setup is not None:
            # The setup comes out of the time to the date before the pieces share what is left.
            left = b.f("run_min_available", sub(mul(available.result, C("min_per_hour", 60)), setup), 1, "min",
                       due["hours_available"] * 60 - m["setup_min"])
            due_fs.append(left)
            per_heads = left.result
        else:
            per_heads = mul(available.result, C("min_per_hour", 60))
        heads_exact = b.f("heads_due_exact", div(mul(head_min_due, qty), per_heads), 2, "heads",
                          due["heads_needed_exact"])
        heads_due = b.f("heads_due", round_up(heads_exact.result), 0, "head" if due["heads_needed"] == 1 else "heads",
                        due["heads_needed"])
        due_fs += [heads_exact, heads_due]
        result = heads_due
        if op:
            ops_due = b.f("operators_due", div(heads_due.result, per_operator), 4,
                          "operator" if due["operators_needed_exact"] == 1 else "operators", due["operators_needed_exact"])
            people_due = b.f("people_due", round_up(ops_due.result), 0,
                             "person" if due["people_needed"] == 1 else "people", due["people_needed"])
            due_fs += [ops_due, people_due]
            result = people_due
        b.step("due", due_fs, result)

    # 7. Thread cost, only where the view carries costs (PowerUser and Admin)
    if view.get("shows_costs") and "cost" in out:
        k = out["cost"]
        price = b.q("cone_price", values["cone_price"], src="setting:cone_price")
        per_cone = [div(p, cone) for p, cone in piece_m_r]
        cpp = b.f("cones_piece", add(*per_cone) if len(per_cone) > 1 else per_cone[0], 4, "cones", n["cones_per_piece"])
        fs = [cpp,
              b.f("cost_piece", mul(cpp.result, price), 4, "", k["thread_per_piece"]),
              b.f("cost_order", mul(total_exact.result, price), 2, "", k["thread_per_order_exact"]),
              b.f("cost_order_up", mul(to_buy.result, price), 2, "", k["thread_per_order_up"])]
        b.step("cost", fs, fs[-1])
    return b


def _picture_step(b: Builder, pic: dict, est: dict, values: dict) -> None:
    """The stitch range from the picture: millimetres per pixel from the typed side, then for each region its area,
    outline and average stroke width, and its low and high stitches by its type; then the totals and the middle. When a
    region's stroke falls near a width limit, the step first shows where each blend begins and ends, then the region's
    share of the wider type, and counts it as that share of one type and the rest of the other."""
    C = lambda key, v: b.q(key, v, constant=True)  # noqa: E731
    lang = "en" if b.i == 0 else "es"
    w = REGION_WORDS[lang]
    on_width = pic["size_side"] == "width"
    typed = b.q("pic_width_typed" if on_width else "pic_height_typed", pic["size_mm"], src="picture_size")
    side_px = b.q("pic_width_px" if on_width else "pic_height_px",
                  pic["width_px"] if on_width else pic["height_px"], 0, src="picture")
    scale = b.f("pic_scale", div(typed, side_px), 6, "mm_px", est["scale_mm_per_px"])
    s = scale.result
    two, per_cm2, per_cm = C("two_n", 2), C("mm2_per_cm2", 100), C("mm_per_cm", 10)
    one, pct = C("one", 1), C("pct", 100)
    density = {kind: (b.q(f"{kind}_low", values[f"picture_{kind}_low"], src=f"setting:picture_{kind}_low"),
                      b.q(f"{kind}_high", values[f"picture_{kind}_high"], src=f"setting:picture_{kind}_high"))
               for kind in ("fill", "satin", "line")}
    fs = [scale]
    # Where each blend begins and ends, shown once, before the first region counted as a blend.
    band: dict[str, tuple[Q, Q]] = {}
    blended = {r["used_type"] for r in est["regions"] if r["used_type"] in ("line_satin", "satin_fill")}
    if blended:
        blend = b.q("blend", values["picture_blend_percent"], src="setting:picture_blend_percent")
        limits = {"line_satin": b.q("line_max", values["picture_line_max_mm"], src="setting:picture_line_max_mm"),
                  "satin_fill": b.q("satin_max", values["picture_satin_max_mm"], src="setting:picture_satin_max_mm")}
        part = div(blend, pct)
        for kind in ("line_satin", "satin_fill"):
            if kind not in blended:
                continue
            start, end = est["bands"][kind]
            f_from = b.f(f"{kind}_from", mul(limits[kind], sub(one, part)), 3, "mm", start)
            f_to = b.f(f"{kind}_to", mul(limits[kind], add(one, part)), 3, "mm", end)
            fs += [f_from, f_to]
            band[kind] = (f_from.result, f_to.result)
    lows, highs = [], []
    for k, r in enumerate(est["regions"], start=1):
        sfx, cs = f'{w["region"]} {k} ({r["color"]})', f"_{k}"
        pixels = b.q("pic_pixels", r["pixels"], 0, sfx, cs, src="picture")
        edges = b.q("pic_edges", r["edges"], 0, sfx, cs, src="picture")
        area = b.f("pic_area", mul(pixels, s, s), 2, "mm2", r["area_mm2"], sfx, cs)
        outline = b.f("pic_outline", mul(edges, s), 2, "mm", r["outline_mm"], sfx, cs)
        stroke = b.f("pic_stroke", div(mul(two, area.result), outline.result), 2, "mm", r["stroke_mm"], sfx, cs)
        fs += [area, outline, stroke]
        kind = r["used_type"]
        if kind == "ignore":
            continue
        tsfx = f'{sfx}, {w[kind]}'
        # A fill by its area in cm²; a satin column or a running line by its length, half its outline, in cm.
        amount = {"fill": div(area.result, per_cm2), "satin": div(div(outline.result, two), per_cm),
                  "line": div(div(outline.result, two), per_cm)}
        if kind in band:
            narrow, wide = ("line", "satin") if kind == "line_satin" else ("satin", "fill")
            start, end = band[kind]
            share = b.f("pic_share", div(sub(stroke.result, start), sub(end, start)), 4, "", r["share"], sfx, cs)
            fs.append(share)
            terms = [add(mul(sub(one, share.result), mul(amount[narrow], density[narrow][i])),
                         mul(share.result, mul(amount[wide], density[wide][i]))) for i in (0, 1)]
        else:
            terms = [mul(amount[kind], density[kind][i]) for i in (0, 1)]
        low = b.f("pic_low", terms[0], 0, "stitches", r["low"], tsfx, cs)
        high = b.f("pic_high", terms[1], 0, "stitches", r["high"], tsfx, cs)
        fs += [low, high]
        lows.append(low.result)
        highs.append(high.result)
    if not lows:
        b.step("picture", fs, scale)
        return
    if len(lows) > 1:
        low_total = b.f("pic_low_total", add(*lows), 0, "stitches", est["low"])
        high_total = b.f("pic_high_total", add(*highs), 0, "stitches", est["high"])
        fs += [low_total, high_total]
        lows, highs = [low_total.result], [high_total.result]
    middle = b.f("pic_middle", div(add(lows[0], highs[0]), two), 0, "stitches", est["middle"])
    fs.append(middle)
    b.step("picture", fs, middle)


def steps(view: dict, lang: str, units: str) -> list[dict]:
    """The steps as the page and the PDF show them."""
    b = build(view, lang, units)
    return [{
        "key": s["key"], "title": s["title"],
        "result": f'{show_number(s["result"].value, s["result"].decimals)} {s["result"].unit}'.strip(),
        "formulas": [f.parts(lang) for f in s["formulas"]],
        "note": s["note"],
    } for s in b.steps]
