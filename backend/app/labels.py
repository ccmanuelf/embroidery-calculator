"""Words for the exports and the settings, in English and Spanish."""

SETTINGS = {
    "en": {
        "needle_mm_per_stitch": "Needle thread per stitch",
        "bobbin_mm_per_stitch": "Bobbin thread per stitch",
        "bobbin_tex": "Bobbin thread tex",
        "bobbin_waste_percent": "Bobbin thread waste",
        "cone_price": "Cone price",
        "bobbin_bom_unit": "Bobbin thread unit in the BOM",
        "cut_margin_in": "Cut margin per side",
        "two_layer_rule": "Two-layer rule by stitch count",
        "two_layer_threshold": "Two-layer threshold",
        "stabilizer_supply": "Backing supply form",
        "stabilizer_sheet_length_in": "Backing sheet length",
        "stabilizer_sheet_width_in": "Backing sheet width",
        "stabilizer_roll_width_in": "Backing roll width",
        "stabilizer_roll_length_yd": "Backing roll length",
        "stabilizer_basis_weight": "Backing basis weight",
        "stabilizer_waste_percent": "Backing waste",
        "topping_supply": "Topping supply form",
        "topping_sheet_length_in": "Topping sheet length",
        "topping_sheet_width_in": "Topping sheet width",
        "topping_roll_width_in": "Topping roll width",
        "topping_roll_length_yd": "Topping roll length",
        "topping_basis_weight": "Topping basis weight",
        "topping_waste_percent": "Topping waste",
        "color_change_s": "Color change",
        "trim_s": "Trim",
        "hoop_change_s": "Hoop change",
        "bobbin_change_on": "Bobbin change event",
        "bobbin_change_s": "Bobbin change time",
        "thread_break_on": "Thread break event",
        "thread_break_s": "Thread break time",
        "thread_break_every_st": "Thread break every",
        "cone_change_on": "Cone change event",
        "cone_change_s": "Cone change time",
        "plan_year": "Plan year",
        "machine_hours_per_week": "Machine hours per week",
    },
    "es": {
        "needle_mm_per_stitch": "Hilo de aguja por puntada",
        "bobbin_mm_per_stitch": "Hilo de bobina por puntada",
        "bobbin_tex": "Tex del hilo de bobina",
        "bobbin_waste_percent": "Desperdicio de hilo de bobina",
        "cone_price": "Precio del cono",
        "bobbin_bom_unit": "Unidad del hilo de bobina en la lista de materiales",
        "cut_margin_in": "Margen de corte por lado",
        "two_layer_rule": "Regla de dos capas por puntadas",
        "two_layer_threshold": "Umbral de dos capas",
        "stabilizer_supply": "Presentación de la entretela",
        "stabilizer_sheet_length_in": "Largo de la hoja de entretela",
        "stabilizer_sheet_width_in": "Ancho de la hoja de entretela",
        "stabilizer_roll_width_in": "Ancho del rollo de entretela",
        "stabilizer_roll_length_yd": "Largo del rollo de entretela",
        "stabilizer_basis_weight": "Gramaje de la entretela",
        "stabilizer_waste_percent": "Desperdicio de entretela",
        "topping_supply": "Presentación del cubridor",
        "topping_sheet_length_in": "Largo de la hoja de cubridor",
        "topping_sheet_width_in": "Ancho de la hoja de cubridor",
        "topping_roll_width_in": "Ancho del rollo de cubridor",
        "topping_roll_length_yd": "Largo del rollo de cubridor",
        "topping_basis_weight": "Gramaje del cubridor",
        "topping_waste_percent": "Desperdicio de cubridor",
        "color_change_s": "Cambio de color",
        "trim_s": "Corte de hilo",
        "hoop_change_s": "Cambio de bastidor",
        "bobbin_change_on": "Evento de cambio de bobina",
        "bobbin_change_s": "Tiempo de cambio de bobina",
        "thread_break_on": "Evento de rotura de hilo",
        "thread_break_s": "Tiempo de rotura de hilo",
        "thread_break_every_st": "Rotura de hilo cada",
        "cone_change_on": "Evento de cambio de cono",
        "cone_change_s": "Tiempo de cambio de cono",
        "plan_year": "Año del plan",
        "machine_hours_per_week": "Horas de máquina por semana",
    },
}

WORDS = {
    "en": {
        "title": "Embroidery calculator: saved result",
        "result": "Result", "run_by": "Run by", "run_at": "Run at", "settings_version": "Settings version",
        "section": "Section", "item": "Item", "per_piece": "Per piece", "per_order": "Per order", "unit": "Unit",
        "bom": "BOM usage", "crp": "Capacity planning", "cost": "Cost (PowerUser and Admin only)",
        "needle": "Needle thread", "bobbin": "Bobbin thread", "backing": "Backing", "topping": "Topping",
        "length": "Length", "weight": "Weight", "cones_exact": "Cones, exact", "cones_up": "Cones to buy",
        "cones_min": "Cones if counted per color, at least", "bobbins_exact": "Bobbins, exact",
        "bobbins_up": "Bobbins to buy", "sheets_exact": "Sheets, exact", "sheets_up": "Sheets to buy",
        "roll_length": "Roll length", "rolls_exact": "Rolls, exact", "rolls_up": "Rolls to buy",
        "cut_size": "Cut size", "cut_area": "Cut area", "area_used": "Area used", "offcut": "Offcut",
        "grams": "Weight from basis weight",
        "cycle": "Cycle", "machine_minutes": "Machine minutes", "machine_hours": "Machine hours",
        "pieces_per_hour": "Pieces per machine hour", "pieces_per_week": "Pieces per week",
        "hours_per_week": "Machine hours per week", "thread_cost": "Needle thread cost",
        "thread_cost_up": "Needle thread cost on cones to buy",
        "settings": "Settings used", "setting": "Setting", "value": "Value", "source": "Source",
        "flags": "Flags", "estimated": "estimated until verified", "differs": "differs from default",
        "one_run": "changed for this run only", "warnings": "Warnings", "row": "Row", "message": "Message",
        "none": "None", "inputs": "Inputs", "bobbin_cross_check": "Bobbin cross-check",
        "legal_max": "legal weekly maximum for the plan year", "entered": "entered",
        "pieces": "pieces", "each": "each", "minutes": "min", "hours": "h",
        "head": "head", "heads": "heads", "u_cones": "cones", "u_rolls": "rolls", "across": "across",
        "bobbin_lasts": "One bobbin lasts about", "bobbin_change_setting": "Bobbin changes counted every",
        "stitches": "stitches",
        "head_comparison": "Heads compared", "heads_col": "Heads", "hours_for_order": "Machine hours for the order",
        "weeks_for_order": "Weeks for the order", "waste": "Thread waste", "cone": "Cone length",
    },
    "es": {
        "title": "Calculadora de bordado: resultado guardado",
        "result": "Resultado", "run_by": "Calculado por", "run_at": "Calculado el",
        "settings_version": "Versión de la configuración",
        "section": "Sección", "item": "Concepto", "per_piece": "Por pieza", "per_order": "Por orden",
        "unit": "Unidad", "bom": "Consumo para la lista de materiales", "crp": "Planeación de capacidad",
        "cost": "Costo (solo PowerUser y Admin)",
        "needle": "Hilo de aguja", "bobbin": "Hilo de bobina", "backing": "Entretela", "topping": "Cubridor",
        "length": "Longitud", "weight": "Peso", "cones_exact": "Conos, exacto", "cones_up": "Conos a comprar",
        "cones_min": "Conos si se cuentan por color, al menos", "bobbins_exact": "Bobinas, exacto",
        "bobbins_up": "Bobinas a comprar", "sheets_exact": "Hojas, exacto", "sheets_up": "Hojas a comprar",
        "roll_length": "Largo de rollo", "rolls_exact": "Rollos, exacto", "rolls_up": "Rollos a comprar",
        "cut_size": "Tamaño de corte", "cut_area": "Área de corte", "area_used": "Área usada",
        "offcut": "Recorte", "grams": "Peso por gramaje",
        "cycle": "Ciclo", "machine_minutes": "Minutos de máquina", "machine_hours": "Horas de máquina",
        "pieces_per_hour": "Piezas por hora de máquina", "pieces_per_week": "Piezas por semana",
        "hours_per_week": "Horas de máquina por semana", "thread_cost": "Costo del hilo de aguja",
        "thread_cost_up": "Costo del hilo de aguja en conos a comprar",
        "settings": "Configuración usada", "setting": "Ajuste", "value": "Valor", "source": "Fuente",
        "flags": "Marcas", "estimated": "estimado hasta verificarse", "differs": "distinto del valor inicial",
        "one_run": "cambiado solo para este cálculo", "warnings": "Avisos", "row": "Fila", "message": "Mensaje",
        "none": "Ninguno", "inputs": "Datos", "bobbin_cross_check": "Verificación de la bobina",
        "legal_max": "máximo legal semanal del año del plan", "entered": "capturado",
        "pieces": "piezas", "each": "piezas", "minutes": "min", "hours": "h",
        "head": "cabeza", "heads": "cabezas", "u_cones": "conos", "u_rolls": "rollos", "across": "a lo ancho",
        "bobbin_lasts": "Una bobina dura cerca de", "bobbin_change_setting": "Cambios de bobina contados cada",
        "stitches": "puntadas",
        "head_comparison": "Cabezas comparadas", "heads_col": "Cabezas",
        "hours_for_order": "Horas de máquina para la orden", "weeks_for_order": "Semanas para la orden",
        "waste": "Desperdicio de hilo", "cone": "Longitud del cono",
    },
}

WARNINGS = {
    "en": {
        "waste_outside": "Bobbin thread waste of {value}% is outside 5 to 30%.",
        "item_waste_outside": "Waste of {value}% on {item} is outside 5 to 30%.",
        "color_rows_differ": "{rows} color rows for {colors} colors.",
        "color_stitches_differ": "Stitches per color add up to {total}, not {stitches}.",
        "color_item_repeated": "A thread item appears on more than one color row; its rows are added together.",
        "two_layer_rule_applied": "Two layers of backing used: the design is above {threshold} stitches.",
        "layers_outside": "{value} layers of backing is above the everyday 1 to 3.",
    },
    "es": {
        "waste_outside": "El desperdicio de hilo de bobina de {value}% está fuera de 5 a 30%.",
        "item_waste_outside": "El desperdicio de {value}% en {item} está fuera de 5 a 30%.",
        "color_rows_differ": "{rows} filas de color para {colors} colores.",
        "color_stitches_differ": "Las puntadas por color suman {total}, no {stitches}.",
        "color_item_repeated": "Un hilo aparece en más de una fila de color; sus filas se suman.",
        "two_layer_rule_applied": "Se usan dos capas de entretela: el diseño pasa de {threshold} puntadas.",
        "layers_outside": "{value} capas de entretela es más que el rango habitual de 1 a 3.",
    },
}

SOURCES = {
    "en": {t: t for t in ("default", "entered", "table", "measured", "mapped", "derived", "estimated")},
    "es": {"default": "inicial", "entered": "capturado", "table": "tabla", "measured": "medido",
           "mapped": "asignado", "derived": "derivado", "estimated": "estimado"},
}


def warning_text(lang: str, warning: dict) -> str:
    template = WARNINGS[lang].get(warning["code"], warning["code"])
    try:
        return template.format(**warning.get("params", {}))
    except (KeyError, IndexError):
        return template


COST_WORDS = ("cost", "thread_cost", "thread_cost_up")


def screen_labels(shows_costs: bool, hidden_settings: set[str]) -> dict:
    """The same words the exports use, for the page, without any cost word when the caller may not see costs."""
    hidden_words = set() if shows_costs else set(COST_WORDS)
    return {lang: {
        "settings": {k: v for k, v in SETTINGS[lang].items() if k not in hidden_settings},
        "words": {k: v for k, v in WORDS[lang].items() if k not in hidden_words},
        "warnings": WARNINGS[lang],
        "sources": SOURCES[lang],
    } for lang in ("en", "es")}


# The report's own words: the PDF and the XLSX open with the answer, then what to buy, then the math.
REPORT = {
    "en": {
        "app": "Embroidery calculator", "summary": "Summary", "math_sheet": "Math",
        "answer_label": "Pieces per week", "answer_unit": "pieces a week",
        "answer_second": "{quantity} pieces take {weeks} weeks · {hours} machine hours",
        "answer_week": "One week is {hours} machine hours on {machine}, {heads} {head_word}",
        "materials": "Materials to buy", "to_buy": "To buy", "exact": "Exact", "detail": "Detail",
        "cones": "Cones of needle thread", "bobbins": "Bobbins", "backing_sheets": "Backing sheets",
        "topping_sheets": "Topping sheets", "backing_rolls": "Backing rolls", "topping_rolls": "Topping rolls",
        "thread_cost": "Thread cost on cones to buy",
        "defaults": "Filled with defaults", "defaults_lead": "Fields left empty took these values.",
        "no_defaults": "Every input was typed.", "field": "Field",
        "math": "The math behind every number",
        "math_lead": "Each result is a named formula with every group in parentheses, then the same formula with this "
                     "run's numbers in it. Work the innermost parentheses first; \"round up of\" means the next whole "
                     "number. Each formula uses the numbers of the line before it as they are shown.",
        "math_xlsx_lead": "Every value in column D is a live formula on the named cells above it, rounded the way the "
                          "page shows it. Change an input in column D and the rest recalculates.",
        "inputs_settings": "Inputs, settings and list values", "step": "Step", "name": "Name", "code": "Code name",
        "formula": "Formula", "numbers": "With this run's numbers", "from": "From",
        "src_typed": "typed", "src_default": "default (left empty)", "src_list": "from the lists",
        "details": "Every result row", "page": "Page {n}", "by": "By Manuel Campos",
        "yes": "yes", "no": "no",
    },
    "es": {
        "app": "Calculadora de bordado", "summary": "Resumen", "math_sheet": "Cálculo",
        "answer_label": "Piezas por semana", "answer_unit": "piezas a la semana",
        "answer_second": "{quantity} piezas toman {weeks} semanas · {hours} horas de máquina",
        "answer_week": "Una semana son {hours} horas de máquina en {machine}, {heads} {head_word}",
        "materials": "Materiales a comprar", "to_buy": "A comprar", "exact": "Exacto", "detail": "Detalle",
        "cones": "Conos de hilo de aguja", "bobbins": "Bobinas", "backing_sheets": "Hojas de entretela",
        "topping_sheets": "Hojas de cubridor", "backing_rolls": "Rollos de entretela", "topping_rolls": "Rollos de cubridor",
        "thread_cost": "Costo de hilo en conos a comprar",
        "defaults": "Llenado con valores predeterminados", "defaults_lead": "Los campos vacíos tomaron estos valores.",
        "no_defaults": "Todos los datos se escribieron.", "field": "Campo",
        "math": "El cálculo detrás de cada número",
        "math_lead": "Cada resultado es una fórmula con nombre y cada grupo entre paréntesis, y luego la misma fórmula "
                     "con los números de este cálculo. Resuelve primero los paréntesis de adentro; \"redondeo hacia "
                     "arriba de\" significa el siguiente número entero. Cada fórmula usa los números de la línea "
                     "anterior tal como se muestran.",
        "math_xlsx_lead": "Cada valor de la columna D es una fórmula viva sobre las celdas con nombre de arriba, "
                          "redondeada como la muestra la página. Cambia un dato en la columna D y lo demás se recalcula.",
        "inputs_settings": "Datos, ajustes y valores de las listas", "step": "Paso", "name": "Nombre",
        "code": "Nombre de código", "formula": "Fórmula", "numbers": "Con los números de este cálculo",
        "from": "Origen", "src_typed": "escrito", "src_default": "predeterminado (vacío)", "src_list": "de las listas",
        "details": "Todas las filas del resultado", "page": "Página {n}", "by": "Por Manuel Campos",
        "yes": "sí", "no": "no",
    },
}
