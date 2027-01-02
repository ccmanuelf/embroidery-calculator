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
        "running_speed_percent": "Average running speed (% of set speed)",
        "setup_min_per_order": "Setup per order",
        "bobbin_change_on": "Bobbin change event",
        "bobbin_change_s": "Bobbin change time",
        "thread_break_on": "Thread break event",
        "thread_break_s": "Thread break time",
        "thread_break_every_st": "Thread break every",
        "cone_change_on": "Cone change event",
        "cone_change_s": "Cone change time",
        "plan_year": "Plan year",
        "machine_hours_per_week": "Machine hours per week",
        "shift_hours": "Shift length",
        "operator_model_on": "Operator model",
        "handling_min_per_piece": "Handling per piece",
        "heads_per_operator": "Heads per operator",
        "single_head_hooping": "Single heads hooped on",
        "picture_fill_low": "Fill density, low",
        "picture_fill_high": "Fill density, high",
        "picture_satin_low": "Satin density, low",
        "picture_satin_high": "Satin density, high",
        "picture_line_low": "Running line density, low",
        "picture_line_high": "Running line density, high",
        "picture_line_max_mm": "Widest running line",
        "picture_satin_max_mm": "Widest satin column",
        "picture_blend_percent": "Blend around each width limit",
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
        "running_speed_percent": "Velocidad media de trabajo (% de la velocidad fijada)",
        "setup_min_per_order": "Preparación por orden",
        "bobbin_change_on": "Evento de cambio de bobina",
        "bobbin_change_s": "Tiempo de cambio de bobina",
        "thread_break_on": "Evento de rotura de hilo",
        "thread_break_s": "Tiempo de rotura de hilo",
        "thread_break_every_st": "Rotura de hilo cada",
        "cone_change_on": "Evento de cambio de cono",
        "cone_change_s": "Tiempo de cambio de cono",
        "plan_year": "Año del plan",
        "machine_hours_per_week": "Horas de máquina por semana",
        "shift_hours": "Duración del turno",
        "operator_model_on": "Modelo de operador",
        "handling_min_per_piece": "Manejo por pieza",
        "heads_per_operator": "Cabezas por operador",
        "single_head_hooping": "Cabeza sencilla embastada en",
        "picture_fill_low": "Densidad de relleno, baja",
        "picture_fill_high": "Densidad de relleno, alta",
        "picture_satin_low": "Densidad de satín, baja",
        "picture_satin_high": "Densidad de satín, alta",
        "picture_line_low": "Densidad de línea corrida, baja",
        "picture_line_high": "Densidad de línea corrida, alta",
        "picture_line_max_mm": "Línea corrida más ancha",
        "picture_satin_max_mm": "Columna de satín más ancha",
        "picture_blend_percent": "Mezcla alrededor de cada límite de ancho",
    },
}

# Settings a result saved before Dec 19 may carry; later versions moved or dropped them, so only saved results name them.
RETIRED_SETTINGS = {
    "en": {"thread_waste_percent": "Thread waste", "cone_length_m": "Cone length",
           "bobbin_change_every_st": "Bobbin change every"},
    "es": {"thread_waste_percent": "Desperdicio de hilo", "cone_length_m": "Longitud del cono",
           "bobbin_change_every_st": "Cambio de bobina cada"},
}


def setting_name(lang: str, name: str) -> str:
    """A setting's name in the reader's language, a retired one included."""
    return SETTINGS[lang].get(name) or RETIRED_SETTINGS[lang].get(name, name)


# A setting's unit, note and choice values, in the reader's language (the seed file keeps the English).
UNIT_WORDS = {
    "en": {},
    "es": {"heads": "cabezas", "stitches": "puntadas", "per cone": "por cono", "stitches per cm²": "puntadas por cm²",
           "stitches per cm": "puntadas por cm"},
}
NOTE_WORDS = {
    "en": {},
    "es": {"estimate; time it on your floor": "estimado; tómelo en su propio piso", "placeholder": "valor de muestra",
           "no commercial source": "sin fuente comercial", "no free source": "sin fuente gratuita",
           "published low": "valor publicado, bajo", "published high": "valor publicado, alto",
           "published": "valor publicado", "estimate; no free source": "estimado; sin fuente gratuita",
           "estimate; published 60, raised for underlay": "estimado; publicado 60, subido por el refuerzo",
           "blank: the legal weekly maximum for the plan year":
               "en blanco: el máximo legal semanal del año del plan"},
}
# The names the seed file ships on its lists, in the reader's language. Only a stored name equal to a shipped one reads
# in Spanish; a name a person typed, and the sizes ("40 wt") and ids, stay as written. Display only: nothing stored is
# renamed.
LIST_WORDS = {
    "en": {},
    "es": {**{f"Thread item {n}": f"Hilo de bordado {n}" for n in range(1, 6)},
           **{f"Machine {n}": f"Máquina {n}" for n in (1, 2, 4)}, "Machine 3 (older)": "Máquina 3 (antigua)",
           "Hoop 1": "Bastidor 1", "Type L": "Tipo L", "Type M": "Tipo M", "Polyester": "Poliéster"},
}


def list_name(name, lang: str):
    """A name on a list (an item, a machine, a hoop, a bobbin, a thread type) as the reader's language shows it."""
    return LIST_WORDS[lang].get(name, name) if isinstance(name, str) else name


CHOICE_WORDS = {
    "en": {"machine": "on the machine", "frames": "on spare frames", "sheet": "pre-cut sheets", "roll": "roll",
           "lb": "pounds", "each": "each"},
    "es": {"machine": "en la máquina", "frames": "en bastidores de repuesto", "sheet": "hojas precortadas",
           "roll": "rollo", "lb": "libras", "each": "piezas"},
}

WORDS = {
    "en": {
        "title": "Embroidery calculator: saved result",
        "result": "Result", "run_by": "Run by", "run_at": "Run at", "settings_version": "Settings version",
        "product": "Product", "description": "Description", "not_named": "not named in the order",
        "default_name": "Order {n}",
        "product_line": "Product: {product}", "no_product": "Product: not named in the order",
        "design_file": "Design file", "from_file_inputs": "Read from the design file",
        "typed_over_inputs": "Typed over the design file", "file_value": "file",
        "picture": "Logo picture", "picture_estimate": "Estimated from the picture",
        "from_picture_inputs": "From the picture's estimate",
        "typed_over_picture_inputs": "Typed over the picture's estimate", "estimate_value": "estimate",
        "picture_range": "{low} to {high} stitches, middle {middle}; {colors} colors",
        "picture_region": "Picture region {n} ({color})", "chosen": "chosen", "to": "to",
        "section": "Section", "item": "Item", "per_piece": "Per piece", "per_order": "Per order", "per_time": "Per period", "unit": "Unit",
        "bom": "BOM usage", "crp": "Capacity planning", "cost": "Cost (PowerUser and Admin only)",
        "needle": "Needle thread", "bobbin": "Bobbin thread", "backing": "Backing", "topping": "Topping",
        "length": "Length", "weight": "Weight", "cones_exact": "Cones, exact", "cones_up": "Cones to buy",
        "cones_min": "Cones if counted per color, at least", "cones_length": "Cones by length", "cones_buy_min": "Cones to buy, at least one per color", "bobbins_exact": "Bobbins, exact",
        "bobbins_up": "Bobbins to buy", "sheets_exact": "Sheets, exact", "sheets_up": "Sheets to buy",
        "roll_length": "Roll length", "rolls_exact": "Rolls, exact", "rolls_up": "Rolls to buy",
        "cut_size": "Cut size", "cut_area": "Cut area", "area_used": "Area used", "offcut": "Offcut",
        "grams": "Weight from basis weight",
        "cycle": "Cycle", "machine_minutes": "Machine minutes", "machine_hours": "Machine hours",
        "pieces_per_hour": "Pieces per machine hour", "pieces_per_week": "Pieces per week",
        "hours_per_week": "Machine hours per week", "thread_cost": "Needle thread cost",
        "thread_cost_up": "Needle thread cost on cones to buy",
        "settings": "Settings used", "setting": "Setting", "value": "Value", "source": "Source",
        "flags": "Flags", "estimated": "estimated until verified",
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
        "rate_head_hour": "Pieces per hour, per head", "rate_head_shift": "Pieces per shift, per head",
        "rate_operator_shift": "Pieces per shift, per operator", "rate_job_shift": "Pieces per shift, whole job",
        "shift_length": "Shift length", "shifts_for_order": "Shifts for the order",
        "head_wait": "Head waiting per piece", "shifts": "shifts",
        "due_date": "Due date", "hours_available": "Machine hours to the due date",
        "hours_spare": "Hours to spare (short when below 0)", "heads_due": "Heads to finish by the due date",
        "people_due": "People to finish by the due date", "person": "person",
        "not_recorded": "not recorded", "solo_by": "this computer", "demo_by": "the public demo",
    },
    "es": {
        "title": "Calculadora de bordado: resultado guardado",
        "result": "Resultado", "run_by": "Calculado por", "run_at": "Calculado el",
        "product": "Producto", "description": "Descripción", "not_named": "no se nombró en la orden",
        "default_name": "Orden {n}",
        "product_line": "Producto: {product}", "no_product": "Producto: no se nombró en la orden",
        "design_file": "Archivo del diseño", "from_file_inputs": "Leído del archivo del diseño",
        "typed_over_inputs": "Escrito sobre el archivo del diseño", "file_value": "archivo",
        "picture": "Imagen del logo", "picture_estimate": "Estimado desde la imagen",
        "from_picture_inputs": "Del estimado de la imagen",
        "typed_over_picture_inputs": "Escrito sobre el estimado de la imagen", "estimate_value": "estimado",
        "picture_range": "{low} a {high} puntadas, punto medio {middle}; {colors} colores",
        "picture_region": "Región {n} de la imagen ({color})", "chosen": "elegido", "to": "a",
        "settings_version": "Versión de la configuración",
        "section": "Sección", "item": "Concepto", "per_piece": "Por pieza", "per_order": "Por orden", "per_time": "Por periodo",
        "unit": "Unidad", "bom": "Consumo para la lista de materiales", "crp": "Planeación de capacidad",
        "cost": "Costo (solo Usuario avanzado y Administrador)",
        "needle": "Hilo de aguja", "bobbin": "Hilo de bobina", "backing": "Entretela", "topping": "Cubridor",
        "length": "Longitud", "weight": "Peso", "cones_exact": "Conos, exacto", "cones_up": "Conos a comprar",
        "cones_min": "Conos si se cuentan por color, al menos", "cones_length": "Conos por longitud", "cones_buy_min": "Conos a comprar, al menos uno por color", "bobbins_exact": "Bobinas, exacto",
        "bobbins_up": "Bobinas a comprar", "sheets_exact": "Hojas, exacto", "sheets_up": "Hojas a comprar",
        "roll_length": "Largo de rollo", "rolls_exact": "Rollos, exacto", "rolls_up": "Rollos a comprar",
        "cut_size": "Tamaño de corte", "cut_area": "Área de corte", "area_used": "Área usada",
        "offcut": "Recorte", "grams": "Peso por gramaje",
        "cycle": "Ciclo", "machine_minutes": "Minutos de máquina", "machine_hours": "Horas de máquina",
        "pieces_per_hour": "Piezas por hora de máquina", "pieces_per_week": "Piezas por semana",
        "hours_per_week": "Horas de máquina por semana", "thread_cost": "Costo del hilo de aguja",
        "thread_cost_up": "Costo del hilo de aguja en conos a comprar",
        "settings": "Configuración usada", "setting": "Ajuste", "value": "Valor", "source": "Fuente",
        "flags": "Marcas", "estimated": "estimado hasta verificarse",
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
        "rate_head_hour": "Piezas por hora, por cabeza", "rate_head_shift": "Piezas por turno, por cabeza",
        "rate_operator_shift": "Piezas por turno, por operador", "rate_job_shift": "Piezas por turno, todo el trabajo",
        "shift_length": "Duración del turno", "shifts_for_order": "Turnos para la orden",
        "head_wait": "Espera de la cabeza por pieza", "shifts": "turnos",
        "due_date": "Fecha de entrega", "hours_available": "Horas de máquina a la fecha de entrega",
        "hours_spare": "Horas de sobra (faltan si es menor que 0)", "heads_due": "Cabezas para terminar a la fecha",
        "people_due": "Personas para terminar a la fecha", "person": "persona",
        "not_recorded": "no registrado", "solo_by": "esta computadora", "demo_by": "la demostración pública",
    },
}

WARNINGS = {
    "en": {
        "waste_outside": "Bobbin thread waste of {value}% is outside 5 to 30%.",
        "shared_waste_outside": "Thread waste of {value}% is outside 5 to 30%.",
        "item_waste_outside": "Waste of {value}% on {item} is outside 5 to 30%.",
        "color_rows_differ": "{rows} color {rows_word} for {colors} {colors_word}.",
        "color_stitches_differ": "Stitches per color add up to {total}, not {stitches}.",
        "color_item_repeated": "A thread item appears on more than one color row; its rows are added together.",
        "two_layer_rule_applied": "Two layers of backing used: the design is above {threshold} stitches.",
        "layers_outside": "{value} layers of backing is above the everyday 1 to 3.",
    },
    "es": {
        "waste_outside": "El desperdicio de hilo de bobina de {value}% está fuera de 5 a 30%.",
        "shared_waste_outside": "El desperdicio de hilo de {value}% está fuera de 5 a 30%.",
        "item_waste_outside": "El desperdicio de {value}% en {item} está fuera de 5 a 30%.",
        "color_rows_differ": "{rows} {rows_word} de color para {colors} {colors_word}.",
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


# The words a warning's counts take, one and many.
COUNT_WORDS = {
    "en": {"rows": ("row", "rows"), "colors": ("color", "colors")},
    "es": {"rows": ("fila", "filas"), "colors": ("color", "colores")},
}


def warning_text(lang: str, warning: dict) -> str:
    code = warning["code"]
    # Before Dec 17 one thread waste served every thread item and the bobbin; its warning names no one thread.
    if code == "waste_outside" and warning.get("row") == "thread_waste_percent":
        code = "shared_waste_outside"
    template = WARNINGS[lang].get(code, code)
    params = dict(warning.get("params", {}))
    for key, (one, many) in COUNT_WORDS[lang].items():
        if key in params:
            params[f"{key}_word"] = one if params[key] == 1 else many
    try:
        return template.format(**params)
    except (KeyError, IndexError):
        return template


# The field a warning is about, by the code it is stored with, in the reader's language: a setting by its name, an
# input by its label, a thread item's waste by the item's name.
WARNING_FIELDS = {
    "en": {"layers": "Backing layers", "stitches_per_color": "Stitches per color"},
    "es": {"layers": "Capas de entretela", "stitches_per_color": "Puntadas por color"},
}


def warning_field(lang: str, row: str, items: dict[str, str]) -> str:
    """A warning's stored field code (`layers`, `bobbin_waste_percent`, `thread_items.<id>.waste_percent`) in words."""
    if row in WARNING_FIELDS[lang]:
        return WARNING_FIELDS[lang][row]
    if row in SETTINGS[lang] or row in RETIRED_SETTINGS[lang]:
        return setting_name(lang, row)
    parts = row.split(".")
    if len(parts) == 3 and parts[0] == "thread_items" and parts[2] == "waste_percent":
        return f'{items.get(parts[1], parts[1])}: {WORDS[lang]["waste"]}'
    return row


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
        "lists": LIST_WORDS[lang],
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
                     "number. Each result shows at the decimals the answer uses, so the math ends on the answer's "
                     "own number.",
        "math_xlsx_lead": "Every value in column D is a live formula on the named cells above it, shown at the "
                          "decimals the page shows. Change an input in column D and the rest recalculates.",
        "inputs_settings": "Inputs, settings and list values", "step": "Step", "name": "Name", "code": "Code name",
        "formula": "Formula", "numbers": "With this run's numbers", "from": "From",
        "src_typed": "typed", "src_default": "default (left empty)", "src_list": "from the lists",
        "src_file": "from the design file", "src_typed_over": "typed over the design file's {n}",
        "src_picture": "from the picture's estimate", "src_typed_over_picture": "typed over the picture's estimate {n}",
        "src_picture_measured": "measured on the picture",
        "details": "Every result row", "page": "Page {n}", "by": "Made by Manuel Campos for the manufacturing industry",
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
                     "con los números de este cálculo. Resuelva primero los paréntesis de adentro; \"redondeo hacia "
                     "arriba de\" significa el siguiente número entero. Cada resultado lleva los decimales de la "
                     "respuesta, así que el cálculo termina en el mismo número de la respuesta.",
        "math_xlsx_lead": "Cada valor de la columna D es una fórmula viva sobre las celdas con nombre de arriba, "
                          "con los decimales que muestra la página. Cambie un dato en la columna D y lo demás se "
                          "recalcula.",
        "inputs_settings": "Datos, ajustes y valores de las listas", "step": "Paso", "name": "Nombre",
        "code": "Nombre de código", "formula": "Fórmula", "numbers": "Con los números de este cálculo",
        "from": "Origen", "src_typed": "escrito", "src_default": "predeterminado (vacío)", "src_list": "de las listas",
        "src_file": "del archivo del diseño", "src_typed_over": "escrito sobre el {n} del archivo del diseño",
        "src_picture": "del estimado de la imagen", "src_typed_over_picture": "escrito sobre el estimado {n} de la imagen",
        "src_picture_measured": "medido en la imagen",
        "details": "Todas las filas del resultado", "page": "Página {n}", "by": "Hecho por Manuel Campos para la industria manufacturera",
        "yes": "sí", "no": "no",
    },
}


# The PDF report's sections: a cover with one line per answer, then Capacity, Cycle time, Materials and Cost, each
# standing alone with its question, conditions, answer, chart and math, then the full tables.
SECTIONS = {
    "en": {
        "report": "Report", "inputs_sheet": "Inputs", "inputs_lead": "Every formula on the Math sheet starts from these named cells. Change a value in column D and every section recalculates.", "condition": "Condition", "marks": "Marks", "go_to_sheet": "Go to", "section_n": "Section {n}: {sheet}", "standalone_xlsx": "Each section has its own sheet: the question, the conditions, the answer and a chart. The Math sheet holds every formula, live; the full tables follow.", "answers": "What this report answers", "section_of": "Section {n} of {total}",
        "go_to": "Section {n}, page {page}", "conditions": "Conditions", "answer": "Answer",
        "math": "The math behind it",
        "math_short": "Work the innermost parentheses first; each result shows at the answer's decimals.",
        "appendix": "Appendix: full tables",
        "appendix_lead": "Every row of the saved result, the heads compared, the settings this run used and the "
                         "warnings, in full.",
        "standalone": "Each section stands on its own: the question it answers, the conditions it used, the answer "
                      "and a chart, so any one can be printed or sent by itself. The math behind every number and the "
                      "full tables are at the end.",
        "meta": "Run by {by} on {at} · settings version {version} · {units}",
        "meta_solo": "Run on this computer on {at} · settings version {version} · {units}",
        "meta_demo": "Run on the public demo on {at} · settings version {version} · {units}",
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
        "chart_heads": "Pieces a week by number of heads",
        "chart_heads_caption_one": "The cycle on {machine}, 1 head, the answer above.",
        "chart_heads_caption": "The same cycle on 1 to {n} {n_word}. The cobalt bar is {machine}, {heads} {head_word}, "
                               "the answer above.",
        "heads_axis": "Heads", "pieces_axis": "Pieces a week",
        "chart_cycle": "Where a cycle's time goes",
        # A result saved with the average running speed opens its caption with that speed (Jan 1)
        "chart_cycle_caption_first": "Sewing runs at {speed} stitches a minute.",
        "chart_cycle_running": "Sewing runs at an average of {speed} stitches a minute, {pct}% of the set {set}.",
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
        "default": "default", "estimate": "estimate", "one_run": "this run only",
        "from_file": "from file", "typed_over_file": "typed over the file's {n}", "c_design_file": "Design file",
        "c_design_size": "Design size", "from_picture": "from the picture",
        "typed_over_picture": "typed over the estimate's {n}", "c_picture": "Logo picture",
        "c_picture_range": "Stitches estimated from the picture",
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
        # The embroidery floor's own order (owner, Dec 20): rate, then time, then people, then the logo and order.
        "rate": "Rate", "time": "Time to finish", "people": "People and heads", "logo": "Logo and order",
        "q_rate": "How many pieces of this design do a head, an operator and the whole job make in an hour and in a "
                  "shift?",
        "q_time": "How long does the {quantity}-piece order take on {machine}?",
        "q_time_due": "How long does the {quantity}-piece order take on {machine}, and does it fit before {due}?",
        "q_people": "How many people does {machine} need for this job, and which side sets the pace?",
        "q_people_due": "How many people does {machine} need for this job, which side sets the pace, and what would "
                        "finish it by {due}?",
        "q_logo": "What does this logo take on the machine: how long is one cycle, and how much of it is sewing and "
                  "how much is stops?",
        "rate_label": "Pieces per hour, per head", "unit_hour": "pieces an hour",
        "rate_head": "Per head: {hour} an hour · {shift} a shift of {shift_h} h",
        "rate_operator": "Per operator, {per} {head_word}: {hour} an hour · {shift} a shift",
        "rate_job": "Whole job, {machine} with {heads} {head_word}: {hour} an hour · {shift} a shift",
        "chart_rate": "Pieces a shift: per head, per operator, whole job",
        "chart_rate_caption": "One shift of {shift_h} h: one head, one operator's heads together, then every head of "
                              "{machine}.",
        "level_head": "Per head", "level_operator": "Per operator", "level_job": "Whole job",
        "rate_axis": "Pieces a shift",
        "time_label": "Machine hours for the order", "unit_hours": "machine hours",
        "time_shifts": "{shifts} shifts of {shift_h} h · {weeks} weeks at {hours_week} h a week",
        "due_fits": "Due {due}: {days} days left, {available} machine hours. The order fits, with {spare} h to spare.",
        "due_short": "Due {due}: {days} days left, {available} machine hours. The order is {short} h short.",
        "c_due": "Due date", "c_shift": "Shift length", "c_handling": "Handling per piece",
        "chart_due": "The order against the time to the due date",
        "chart_due_caption": "Machine hours from today to the due date, at the machine hours a week above.",
        "order_needs": "The order needs", "hours_to_due": "Machine hours to {due}", "hours_to_due_plain": "Machine hours to the due date",
        "to_spare": "To spare", "short": "Short",
        "bar_due": "The bar: the order's {hours} h against the {available} machine hours to {due}",
        "bar_week": "The bar: the order's {hours} h against one week, {week} machine hours on {machine}, {heads} {head_word}",
        "people_label": "People needed", "unit_people": "people", "unit_person": "person",
        "heads_label": "Heads on the machine", "unit_heads": "heads",
        "people_ops": "{operators} operators for {heads} {head_word}, {per} {per_word} each",
        "wait_line": "Each head waits {wait} min a piece for its operator, after it sews",
        "wait_none": "Heads don't wait: the machine sets the pace, so the operator has time to spare",
        "wait_not_recorded": "How long a head waits for its operator: not recorded (saved before the wait was worked "
                             "out)",
        "shared_here_one": "the one here", "shared_here": "the {heads} here",
        "shared_line": "One operator tends {per} heads: {here} and {rest} on other machines, so this "
                       "machine gets {operators} of an operator, and each piece waits for the operator's round",
        "due_people": "To finish by {due}: {heads} {head_word} of this kind and {people} {people_word}",
        "due_heads": "To finish by {due}: {heads} {head_word} of this kind",
        "model_off": "The operator model is off: the machine alone sets the pace",
        "cover_rate": "{shift} a shift per head · whole job {job} an hour, {job_shift} a shift",
        "cover_rate_op": "{shift} a shift per head · per operator {op} an hour · whole job {job} an hour, {job_shift} a shift",
        "cover_time": "{shifts} shifts of {shift_h} h · {weeks} weeks",
        "cover_time_fits": "{shifts} shifts · fits by {due}, {spare} h to spare",
        "cover_time_short": "{shifts} shifts · {short} h short of {due}",
        # A result saved before the shift length existed (Dec 20) recorded none (owner, D6, Dec 23).
        "rate_head_no_shift": "Per head: {hour} an hour · a shift: not recorded",
        "rate_operator_no_shift": "Per operator, {per} {head_word}: {hour} an hour · a shift: not recorded",
        "rate_job_no_shift": "Whole job, {machine} with {heads} {head_word}: {hour} an hour · a shift: not recorded",
        "time_shifts_no_shift": "Shifts: not recorded · {weeks} weeks at {hours_week} h a week",
        "cover_rate_no_shift": "a shift per head: not recorded · whole job {job} an hour",
        "cover_rate_op_no_shift": "a shift per head: not recorded · per operator {op} an hour · whole job {job} an "
                                  "hour",
        "cover_time_no_shift": "shifts: not recorded · {weeks} weeks",
        "cover_time_fits_no_shift": "shifts: not recorded · fits by {due}, {spare} h to spare",
        "cover_time_short_no_shift": "shifts: not recorded · {short} h short of {due}",
        "cover_people": "{operators} operators for {heads} {head_word} · limited by {limit}",
        "cover_people_off": "operator model off · {heads} {head_word}",
        "people_unit": "people needed", "person_unit": "person needed", "heads_unit": "heads",
        "math_all": "The math behind every number",
        "math_all_lead": "Every result of this run, in the order the calculation works it out. Work the innermost "
                         "parentheses first; each result shows at the answer's decimals.",
    },
    "es": {
        "report": "Reporte", "inputs_sheet": "Entradas", "inputs_lead": "Cada fórmula de la hoja Cálculo parte de estas celdas con nombre. Cambie un valor de la columna D y todas las secciones se recalculan.", "condition": "Condición", "marks": "Marcas", "go_to_sheet": "Ir a", "section_n": "Sección {n}: {sheet}", "standalone_xlsx": "Cada sección tiene su propia hoja: la pregunta, las condiciones, la respuesta y una gráfica. La hoja Cálculo tiene cada fórmula, viva; siguen las tablas completas.", "answers": "Lo que responde este reporte", "section_of": "Sección {n} de {total}",
        "go_to": "Sección {n}, página {page}", "conditions": "Condiciones", "answer": "Respuesta",
        "math": "El cálculo detrás",
        "math_short": "Resuelva primero los paréntesis de adentro; cada resultado lleva los decimales de la respuesta.",
        "appendix": "Anexo: tablas completas",
        "appendix_lead": "Cada fila del resultado guardado, las cabezas comparadas, la configuración que usó esta "
                         "corrida y las advertencias, completas.",
        "standalone": "Cada sección se sostiene sola: la pregunta que responde, las condiciones que usó, la "
                      "respuesta y una gráfica, así que cualquiera puede imprimirse o enviarse por separado. El "
                      "cálculo detrás de cada número y las tablas completas van al final.",
        "meta": "Calculado por {by} el {at} · versión de configuración {version} · {units}",
        "meta_solo": "Calculado en esta computadora el {at} · versión de configuración {version} · {units}",
        "meta_demo": "Calculado en la demostración pública el {at} · versión de configuración {version} · {units}",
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
        "chart_heads": "Piezas a la semana por número de cabezas",
        "chart_heads_caption_one": "El ciclo en {machine}, 1 cabeza, la respuesta de arriba.",
        "chart_heads_caption": "El mismo ciclo en 1 a {n} {n_word}. La barra cobalto es {machine}, {heads} {head_word}, "
                               "la respuesta de arriba.",
        "heads_axis": "Cabezas", "pieces_axis": "Piezas a la semana",
        "chart_cycle": "En qué se va el tiempo de un ciclo",
        "chart_cycle_caption_first": "La costura corre a {speed} puntadas por minuto.",
        "chart_cycle_running": "La costura corre en promedio a {speed} puntadas por minuto, el {pct}% de las {set} "
                               "fijadas.",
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
        "entered": "capturado", "default": "predeterminado", "estimate": "estimado",
        "from_file": "del archivo", "typed_over_file": "escrito sobre el {n} del archivo",
        "c_design_file": "Archivo del diseño", "c_design_size": "Tamaño del diseño",
        "from_picture": "de la imagen", "typed_over_picture": "escrito sobre el {n} del estimado",
        "c_picture": "Imagen del logo", "c_picture_range": "Puntadas estimadas desde la imagen",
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
        "rate": "Ritmo", "time": "Tiempo para terminar", "people": "Personas y cabezas", "logo": "Logo y orden",
        "q_rate": "¿Cuántas piezas de este diseño hacen una cabeza, un operador y todo el trabajo en una hora y en un "
                  "turno?",
        "q_time": "¿Cuánto tarda la orden de {quantity} piezas en {machine}?",
        "q_time_due": "¿Cuánto tarda la orden de {quantity} piezas en {machine}, y alcanza antes del {due}?",
        "q_people": "¿Cuántas personas necesita {machine} para este trabajo, y qué lado marca el ritmo?",
        "q_people_due": "¿Cuántas personas necesita {machine} para este trabajo, qué lado marca el ritmo, y qué haría "
                        "falta para terminarlo para el {due}?",
        "q_logo": "¿Qué toma este logo en la máquina: cuánto dura un ciclo, y cuánto es costura y cuánto son paros?",
        "rate_label": "Piezas por hora, por cabeza", "unit_hour": "piezas por hora",
        "rate_head": "Por cabeza: {hour} por hora · {shift} por turno de {shift_h} h",
        "rate_operator": "Por operador, {per} {head_word}: {hour} por hora · {shift} por turno",
        "rate_job": "Todo el trabajo, {machine} con {heads} {head_word}: {hour} por hora · {shift} por turno",
        "chart_rate": "Piezas por turno: por cabeza, por operador, todo el trabajo",
        "chart_rate_caption": "Un turno de {shift_h} h: una cabeza, las cabezas de un operador juntas, y luego todas "
                              "las cabezas de {machine}.",
        "level_head": "Por cabeza", "level_operator": "Por operador", "level_job": "Todo el trabajo",
        "rate_axis": "Piezas por turno",
        "time_label": "Horas de máquina para la orden", "unit_hours": "horas de máquina",
        "time_shifts": "{shifts} turnos de {shift_h} h · {weeks} semanas a {hours_week} h por semana",
        "due_fits": "Entrega {due}: quedan {days} días, {available} horas de máquina. La orden alcanza, con {spare} h "
                    "de sobra.",
        "due_short": "Entrega {due}: quedan {days} días, {available} horas de máquina. A la orden le faltan {short} h.",
        "c_due": "Fecha de entrega", "c_shift": "Duración del turno", "c_handling": "Manejo por pieza",
        "chart_due": "La orden contra el tiempo a la fecha de entrega",
        "chart_due_caption": "Horas de máquina de hoy a la fecha de entrega, a las horas de máquina por semana de "
                             "arriba.",
        "order_needs": "La orden necesita", "hours_to_due": "Horas de máquina hasta el {due}",
        "hours_to_due_plain": "Horas de máquina hasta la fecha de entrega", "to_spare": "De sobra", "short": "Faltan",
        "bar_due": "La barra: las {hours} h de la orden contra las {available} horas de máquina hasta el {due}",
        "bar_week": "La barra: las {hours} h de la orden contra una semana, {week} horas de máquina en {machine}, {heads} {head_word}",
        "people_label": "Personas necesarias", "unit_people": "personas", "unit_person": "persona",
        "heads_label": "Cabezas en la máquina", "unit_heads": "cabezas",
        "people_ops": "{operators} operadores para {heads} {head_word}, {per} {per_word} cada uno",
        "wait_line": "Cada cabeza espera {wait} min por pieza a su operador, después de bordar",
        "wait_none": "Las cabezas no esperan: la máquina marca el ritmo, así que al operador le sobra tiempo",
        "wait_not_recorded": "Cuánto espera una cabeza a su operador: no registrado (guardado antes de calcular la "
                             "espera)",
        "shared_here_one": "la de aquí", "shared_here": "las {heads} de aquí",
        "shared_line": "Un operador atiende {per} cabezas: {here} y {rest} en otras máquinas, así que a "
                       "esta máquina le toca {operators} de un operador, y cada pieza espera la vuelta del operador",
        "due_people": "Para tenerla lista para el {due}: {heads} {head_word} de este tipo y {people} {people_word}",
        "due_heads": "Para tenerla lista para el {due}: {heads} {head_word} de este tipo",
        "model_off": "El modelo de operador está apagado: solo la máquina marca el ritmo",
        "cover_rate": "{shift} por turno por cabeza · todo el trabajo {job} por hora, {job_shift} por turno",
        "cover_rate_op": "{shift} por turno por cabeza · por operador {op} por hora · todo el trabajo {job} por hora, {job_shift} por turno",
        "cover_time": "{shifts} turnos de {shift_h} h · {weeks} semanas",
        "cover_time_fits": "{shifts} turnos · alcanza al {due}, con {spare} h de sobra",
        "cover_time_short": "{shifts} turnos · faltan {short} h para el {due}",
        # Un resultado guardado antes de que existiera la duración del turno (20 dic) no la registró.
        "rate_head_no_shift": "Por cabeza: {hour} por hora · por turno: no registrado",
        "rate_operator_no_shift": "Por operador, {per} {head_word}: {hour} por hora · por turno: no registrado",
        "rate_job_no_shift": "Todo el trabajo, {machine} con {heads} {head_word}: {hour} por hora · por turno: "
                             "no registrado",
        "time_shifts_no_shift": "Turnos: no registrado · {weeks} semanas a {hours_week} h por semana",
        "cover_rate_no_shift": "por turno por cabeza: no registrado · todo el trabajo {job} por hora",
        "cover_rate_op_no_shift": "por turno por cabeza: no registrado · por operador {op} por hora · todo el trabajo "
                                  "{job} por hora",
        "cover_time_no_shift": "turnos: no registrado · {weeks} semanas",
        "cover_time_fits_no_shift": "turnos: no registrado · alcanza al {due}, con {spare} h de sobra",
        "cover_time_short_no_shift": "turnos: no registrado · faltan {short} h para el {due}",
        "cover_people": "{operators} operadores para {heads} {head_word} · limitado por {limit}",
        "cover_people_off": "modelo de operador apagado · {heads} {head_word}",
        "people_unit": "personas necesarias", "person_unit": "persona necesaria", "heads_unit": "cabezas",
        "math_all": "El cálculo detrás de cada número",
        "math_all_lead": "Cada resultado de esta corrida, en el orden en que el cálculo lo resuelve. Resuelva primero "
                         "los paréntesis de adentro; cada resultado lleva los decimales de la respuesta.",
    },
}
