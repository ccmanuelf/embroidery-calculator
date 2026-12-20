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
        "operator_model_on": "Operator model",
        "handling_min_per_piece": "Handling per piece",
        "heads_per_operator": "Heads per operator",
        "single_head_hooping": "Single heads hooped on",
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
        "operator_model_on": "Modelo de operador",
        "handling_min_per_piece": "Manejo por pieza",
        "heads_per_operator": "Cabezas por operador",
        "single_head_hooping": "Cabeza sencilla embastada en",
    },
}

# A setting's unit, note and choice values, in the reader's language (the seed file keeps the English).
UNIT_WORDS = {
    "en": {},
    "es": {"heads": "cabezas", "stitches": "puntadas", "per cone": "por cono"},
}
NOTE_WORDS = {
    "en": {},
    "es": {"estimate; time it on your floor": "estimado; tómelo en su propio piso", "placeholder": "valor de muestra",
           "no commercial source": "sin fuente comercial", "no free source": "sin fuente gratuita"},
}
CHOICE_WORDS = {
    "en": {"machine": "on the machine", "frames": "on spare frames"},
    "es": {"machine": "en la máquina", "frames": "en bastidores de repuesto"},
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
        "bobbin_lasts": "One bobbin lasts about", "bobbin_change_setting": "Bobbin changes counted every", "typed": "typed",
        "stitches": "stitches",
        "head_comparison": "Heads compared", "heads_col": "Heads", "hours_for_order": "Machine hours for the order",
        "weeks_for_order": "Weeks for the order", "waste": "Thread waste", "cone": "Cone length",
        "operators_col": "Operators", "operator": "Operator", "hooping": "Hooping",
        "hooping_machine": "on the machine, the head stands still while each piece is handled",
        "hooping_frames": "on spare frames while the heads sew, the machine stops only for the frame change",
        "heads_per_operator": "Heads per operator", "operator_hours": "Operator hours",
        "handling": "Operator handling", "head_min_machine": "Head minutes, machine side",
        "head_min_operator": "Head minutes, operator side", "head_min": "Head minutes per piece",
        "limited_by": "Limited by", "limit_operator": "the operator", "limit_machine": "the machine",
        "operators_on_machine": "Operators on this machine", "people_needed": "People needed",
        "people": "people", "operator_minutes": "Operator minutes",
        "pieces_per_operator_hour": "Pieces per operator hour", "pieces_per_operator_week": "Pieces per operator per week",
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
        "bobbin_lasts": "Una bobina dura cerca de", "bobbin_change_setting": "Cambios de bobina contados cada", "typed": "escrito",
        "stitches": "puntadas",
        "head_comparison": "Cabezas comparadas", "heads_col": "Cabezas",
        "hours_for_order": "Horas de máquina para la orden", "weeks_for_order": "Semanas para la orden",
        "waste": "Desperdicio de hilo", "cone": "Longitud del cono",
        "operators_col": "Operadores", "operator": "Operador", "hooping": "Embastado",
        "hooping_machine": "en la máquina, la cabeza se detiene mientras se maneja cada pieza",
        "hooping_frames": "en bastidores de repuesto mientras las cabezas bordan, la máquina solo se detiene para el "
                          "cambio de bastidor",
        "heads_per_operator": "Cabezas por operador", "operator_hours": "Horas de operador",
        "handling": "Manejo del operador", "head_min_machine": "Minutos por cabeza, lado máquina",
        "head_min_operator": "Minutos por cabeza, lado operador", "head_min": "Minutos por cabeza por pieza",
        "limited_by": "Limitado por", "limit_operator": "el operador", "limit_machine": "la máquina",
        "operators_on_machine": "Operadores en esta máquina", "people_needed": "Personas necesarias",
        "people": "personas", "operator_minutes": "Minutos de operador",
        "pieces_per_operator_hour": "Piezas por hora de operador",
        "pieces_per_operator_week": "Piezas por operador por semana",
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
        "units": UNIT_WORDS[lang], "notes": NOTE_WORDS[lang], "choices": CHOICE_WORDS[lang],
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


# The PDF report's sections: a cover with one line per answer, then Capacity, Cycle time, Materials and Cost, each
# standing alone with its question, conditions, answer, chart and math, then the full tables.
SECTIONS = {
    "en": {
        "report": "Report", "inputs_sheet": "Inputs", "inputs_lead": "Every formula in the section sheets starts from these named cells. Change a value in column D and every section recalculates.", "condition": "Condition", "marks": "Marks", "go_to_sheet": "Go to", "section_n": "Section {n}: {sheet}", "standalone_xlsx": "Each section has its own sheet: the question, the conditions, the answer, a chart and its math as live formulas. The full tables follow.", "answers": "What this report answers", "section_of": "Section {n} of {total}",
        "go_to": "Section {n}, page {page}", "conditions": "Conditions", "answer": "Answer",
        "math": "The math behind it",
        "math_short": "Work the innermost parentheses first; each formula uses the shown numbers of the one before.",
        "appendix": "Appendix: full tables",
        "appendix_lead": "Every row of the saved result, the heads compared, the settings this run used and the "
                         "warnings, in full.",
        "standalone": "Each section stands on its own: the question it answers, the conditions it used, the answer, a "
                      "chart and the math behind it, so any one can be printed or sent by itself. The full tables are "
                      "at the end.",
        "meta": "Run by {by} on {at} · settings version {version} · {units}",
        "meta_solo": "Run on this computer on {at} · settings version {version} · {units}",
        "units_us": "yards and inches", "units_metric": "metric",
        "capacity": "Capacity", "cycle": "Cycle time", "materials": "Materials", "cost": "Cost",
        "q_capacity": "How many pieces a week can {machine} make of this design, and how long does the {quantity}-piece "
                      "order take?",
        "q_cycle": "How long does one machine cycle take, and how much of it is sewing and how much is stops?",
        "q_materials": "How much needle thread, bobbin thread and stabilizer does the order use, and what is there to "
                       "buy?",
        "q_cost": "What does the needle thread for this order cost?",
        "cover_capacity": "{quantity} pieces take {weeks} weeks · {hours} machine hours",
        "cover_cycle": "{per_piece} machine minutes per piece on {heads} {head_word}",
        "cover_materials": "{bobbins} bobbins · {stabilizer}",
        "cover_cost": "on {cones} cones to buy · {per_piece} per piece",
        "pieces_week": "pieces a week", "min_cycle": "min a cycle", "cones_unit": "cones of needle thread",
        "cost_unit": "thread cost",
        "cycle_label": "Minutes per machine cycle",
        "cycle_line": "{per_piece} machine minutes per piece: one cycle sews {pieces} {piece_word} on {heads} {head_word}",
        "cycle_split": "Sewing {sew} min · stops {stops} min",
        "week_ticks": "; the bar shows the order's {hours} h against that week",
        "chart_heads": "Pieces a week by number of heads",
        "chart_heads_caption": "The same cycle on 1 to {n} heads. The cobalt bar is {machine} with its {heads} heads, "
                               "the answer above.",
        "heads_axis": "Heads", "pieces_axis": "Pieces a week",
        "chart_cycle": "Where a cycle's time goes",
        "chart_cycle_caption": "Sewing runs at {speed} stitches a minute. Stops are the color changes, trims, the hoop "
                               "change and any events counted in the settings.",
        "sewing": "Sewing", "stops": "Stops",
        "color_changes": "Color changes ({n} × {s} s)", "trims": "Trims ({n} × {s} s)", "hoop_change": "Hoop change",
        "bobbin_change": "Bobbin changes", "thread_break": "Thread breaks", "cone_change": "Cone changes",
        "chart_cost": "What the cones to buy pay for",
        "chart_cost_caption": "Cones are bought whole, so part of the cost buys thread left on the last cones.",
        "thread_used": "Thread the order uses", "left_on_cones": "Left on the cones",
        "cost_label": "Needle thread cost on the cones to buy",
        "cost_line": "The thread the order uses costs {exact} · {per_piece} per piece",
        "cost_rate": "At {price} a cone, a placeholder rate to set under Settings and lists",
        "materials_note": "Counts to buy are rounded up to whole cones, bobbins, sheets or rolls; the exact amount is "
                          "under each one.",
        "c_quantity": "Order quantity", "c_machine": "Machine", "c_heads": "Heads", "c_speed": "Speed",
        "c_hours": "Machine hours per week", "c_per_hoop": "Pieces per hoop", "c_logos": "Logos per piece",
        "c_compare": "Heads compared, up to", "c_stitches": "Stitch count per logo", "c_colors": "Colors",
        "c_trims": "Trims", "c_thread": "Needle thread item", "c_thread_waste": "Needle thread waste", "c_bobbin": "Bobbin", "c_hoop": "Hoop",
        "c_layers": "Backing layers", "c_topping": "Topping", "c_events": "Events counted",
        "c_bobbin_life": "Stitches one bobbin lasts", "c_cones": "Cones to buy", "c_supply": "Stabilizer supply",
        "spm": "{v} stitches a minute", "pieces": "{v} pieces", "legal": "legal max {year}", "entered": "entered",
        "default": "default", "estimate": "estimate", "changed": "changed", "one_run": "this run only",
        "typed": "typed", "calculated": "calculated", "none": "none", "on": "on", "off": "off",
        "sheets": "sheets {l} × {w} in", "rolls": "rolls {w} in wide", "head": "head", "heads": "heads",
        "piece": "piece", "pieces_word": "pieces",
        "c_per_operator": "Heads per operator",
        "cycle_line_paced": "{per_piece} machine minutes per piece, at the pace {pace}; one cycle sews {pieces} "
                            "{piece_word} on {heads} {head_word}",
        "people_line": "People needed: {people} · operators on this machine: {operators} · heads per operator: "
                       "{per_operator}",
        "limit_line": "Limited by {limit} · pieces per operator a week: {per_operator_week}",
        "limit_operator": "the operator", "limit_machine": "the machine",
        "pace_operator": "of the operator", "pace_machine": "of the machine",
        "c_hooping": "Hooping",
        "hooping_machine": "on the machine", "hooping_frames": "on spare frames",
        "hooping_machine_line": "Hooped on the machine: the head stands still while each piece is handled",
        "hooping_frames_line": "Hooped on spare frames while the heads sew: the machine stops only for the frame change",
        "frame_change": "Frame change (spare frames)",
        "chart_cycle_caption_frames": "Sewing runs at {speed} stitches a minute. Stops are the color changes, trims, "
                                      "the frame change and any events counted in the settings; the garments are "
                                      "hooped on spare frames while the heads sew.",
        "chart_cycle_caption_hooped": "Sewing runs at {speed} stitches a minute. Stops are the color changes, trims "
                                      "and any events counted in the settings; hooping is in the operator's handling.",
    },
    "es": {
        "report": "Reporte", "inputs_sheet": "Entradas", "inputs_lead": "Cada fórmula de las hojas de sección parte de estas celdas con nombre. Cambie un valor de la columna D y todas las secciones se recalculan.", "condition": "Condición", "marks": "Marcas", "go_to_sheet": "Ir a", "section_n": "Sección {n}: {sheet}", "standalone_xlsx": "Cada sección tiene su propia hoja: la pregunta, las condiciones, la respuesta, una gráfica y su cálculo con fórmulas vivas. Siguen las tablas completas.", "answers": "Lo que responde este reporte", "section_of": "Sección {n} de {total}",
        "go_to": "Sección {n}, página {page}", "conditions": "Condiciones", "answer": "Respuesta",
        "math": "El cálculo detrás",
        "math_short": "Resuelva primero los paréntesis de adentro; cada fórmula usa los números mostrados de la anterior.",
        "appendix": "Anexo: tablas completas",
        "appendix_lead": "Cada fila del resultado guardado, las cabezas comparadas, la configuración que usó esta "
                         "corrida y las advertencias, completas.",
        "standalone": "Cada sección se sostiene sola: la pregunta que responde, las condiciones que usó, la "
                      "respuesta, una gráfica y el cálculo detrás, así que cualquiera puede imprimirse o enviarse por "
                      "separado. Las tablas completas van al final.",
        "meta": "Corrido por {by} el {at} · versión de configuración {version} · {units}",
        "meta_solo": "Corrido en esta computadora el {at} · versión de configuración {version} · {units}",
        "units_us": "yardas y pulgadas", "units_metric": "métrico",
        "capacity": "Capacidad", "cycle": "Tiempo de ciclo", "materials": "Materiales", "cost": "Costo",
        "q_capacity": "¿Cuántas piezas a la semana puede hacer {machine} de este diseño, y cuánto tarda la orden de "
                      "{quantity} piezas?",
        "q_cycle": "¿Cuánto dura un ciclo de máquina, y cuánto es costura y cuánto son paros?",
        "q_materials": "¿Cuánto hilo de aguja, hilo de bobina y entretela usa la orden, y qué hay que comprar?",
        "q_cost": "¿Cuánto cuesta el hilo de aguja de esta orden?",
        "cover_capacity": "{quantity} piezas toman {weeks} semanas · {hours} horas de máquina",
        "cover_cycle": "{per_piece} minutos de máquina por pieza en {heads} {head_word}",
        "cover_materials": "{bobbins} bobinas · {stabilizer}",
        "cover_cost": "en {cones} conos a comprar · {per_piece} por pieza",
        "pieces_week": "piezas a la semana", "min_cycle": "min por ciclo", "cones_unit": "conos de hilo de aguja",
        "cost_unit": "costo de hilo",
        "cycle_label": "Minutos por ciclo de máquina",
        "cycle_line": "{per_piece} minutos de máquina por pieza: un ciclo borda {pieces} {piece_word} en {heads} "
                      "{head_word}",
        "cycle_split": "Costura {sew} min · paros {stops} min",
        "week_ticks": "; la barra muestra las {hours} h de la orden contra esa semana",
        "chart_heads": "Piezas a la semana por número de cabezas",
        "chart_heads_caption": "El mismo ciclo en 1 a {n} cabezas. La barra cobalto es {machine} con sus {heads} "
                               "cabezas, la respuesta de arriba.",
        "heads_axis": "Cabezas", "pieces_axis": "Piezas a la semana",
        "chart_cycle": "En qué se va el tiempo de un ciclo",
        "chart_cycle_caption": "La costura corre a {speed} puntadas por minuto. Los paros son los cambios de color, "
                               "los cortes, el cambio de bastidor y los eventos que cuenta la configuración.",
        "sewing": "Costura", "stops": "Paros",
        "color_changes": "Cambios de color ({n} × {s} s)", "trims": "Cortes de hilo ({n} × {s} s)",
        "hoop_change": "Cambio de bastidor", "bobbin_change": "Cambios de bobina", "thread_break": "Roturas de hilo",
        "cone_change": "Cambios de cono",
        "chart_cost": "Lo que pagan los conos a comprar",
        "chart_cost_caption": "Los conos se compran enteros, así que parte del costo paga hilo que queda en los "
                              "últimos conos.",
        "thread_used": "Hilo que usa la orden", "left_on_cones": "Queda en los conos",
        "cost_label": "Costo del hilo de aguja en los conos a comprar",
        "cost_line": "El hilo que usa la orden cuesta {exact} · {per_piece} por pieza",
        "cost_rate": "A {price} por cono, una tarifa de ejemplo que se ajusta en Configuración y listas",
        "materials_note": "Lo que se compra se redondea hacia arriba a conos, bobinas, hojas o rollos enteros; la "
                          "cantidad exacta va debajo de cada uno.",
        "c_quantity": "Cantidad de la orden", "c_machine": "Máquina", "c_heads": "Cabezas", "c_speed": "Velocidad",
        "c_hours": "Horas por semana", "c_per_hoop": "Piezas por bastidor", "c_logos": "Logos por pieza",
        "c_compare": "Comparar hasta", "c_stitches": "Puntadas por logo", "c_colors": "Colores",
        "c_trims": "Cortes de hilo", "c_thread": "Hilo de aguja", "c_thread_waste": "Desperdicio del hilo de aguja", "c_bobbin": "Bobina", "c_hoop": "Bastidor",
        "c_layers": "Capas de entretela", "c_topping": "Cubridor", "c_events": "Eventos contados",
        "c_bobbin_life": "Puntadas que dura una bobina", "c_cones": "Conos a comprar",
        "c_supply": "Presentación de la entretela",
        "spm": "{v} puntadas por minuto", "pieces": "{v} piezas", "legal": "máximo legal {year}",
        "entered": "capturado", "default": "predeterminado", "estimate": "estimado", "changed": "cambiado",
        "one_run": "solo esta corrida", "typed": "escrito", "calculated": "calculado", "none": "ninguno",
        "on": "sí", "off": "no", "sheets": "hojas de {l} × {w} in", "rolls": "rollos de {w} in de ancho",
        "head": "cabeza", "heads": "cabezas", "piece": "pieza", "pieces_word": "piezas",
        "c_per_operator": "Cabezas por operador",
        "cycle_line_paced": "{per_piece} minutos de máquina por pieza, al ritmo {pace}; un ciclo borda {pieces} "
                            "{piece_word} en {heads} {head_word}",
        "people_line": "Personas necesarias: {people} · operadores en esta máquina: {operators} · cabezas por "
                       "operador: {per_operator}",
        "limit_line": "Limitado por {limit} · piezas por operador a la semana: {per_operator_week}",
        "limit_operator": "el operador", "limit_machine": "la máquina",
        "pace_operator": "del operador", "pace_machine": "de la máquina",
        "c_hooping": "Embastado",
        "hooping_machine": "en la máquina", "hooping_frames": "en bastidores de repuesto",
        "hooping_machine_line": "Embastado en la máquina: la cabeza se detiene mientras se maneja cada pieza",
        "hooping_frames_line": "Embastado en bastidores de repuesto mientras las cabezas bordan: la máquina solo se "
                               "detiene para el cambio de bastidor",
        "frame_change": "Cambio de bastidor (de repuesto)",
        "chart_cycle_caption_frames": "La costura corre a {speed} puntadas por minuto. Los paros son los cambios de "
                                      "color, los cortes, el cambio de bastidor y los eventos que cuenta la "
                                      "configuración; las prendas se embastan en bastidores de repuesto mientras "
                                      "las cabezas bordan.",
        "chart_cycle_caption_hooped": "La costura corre a {speed} puntadas por minuto. Los paros son los cambios de "
                                      "color, los cortes y los eventos que cuenta la configuración; el embastado va en "
                                      "el manejo del operador.",
    },
}
