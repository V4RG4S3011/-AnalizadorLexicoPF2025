#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Genera la documentacion PDF del Analizador Lexico PF2025.
Incluye: portada, indice, introduccion, ER, AFD, gramaticas,
implementacion, conclusiones y referencias.
"""

import os
import hashlib
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch, cm
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.lib import colors
from reportlab.platypus import (
    Paragraph, Spacer, PageBreak, Table, TableStyle,
    KeepTogether, CondPageBreak
)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.platypus import SimpleDocTemplate
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily

# ━━ Color Palette ━━
ACCENT = colors.HexColor('#1d7795')
TEXT_PRIMARY = colors.HexColor('#1e1e1c')
TEXT_MUTED = colors.HexColor('#908c84')
BG_SURFACE = colors.HexColor('#e1ddd4')
BG_PAGE = colors.HexColor('#f2f1f0')

TABLE_HEADER_COLOR = ACCENT
TABLE_HEADER_TEXT = colors.white
TABLE_ROW_EVEN = colors.white
TABLE_ROW_ODD = BG_SURFACE

# ━━ Font Registration ━━
pdfmetrics.registerFont(TTFont('Times New Roman', '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf'))
pdfmetrics.registerFont(TTFont('Calibri', '/usr/share/fonts/truetype/english/Carlito-Regular.ttf'))
pdfmetrics.registerFont(TTFont('DejaVuSans', '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'))

registerFontFamily('Times New Roman', normal='Times New Roman', bold='Times New Roman')
registerFontFamily('Calibri', normal='Calibri', bold='Calibri')
registerFontFamily('DejaVuSans', normal='DejaVuSans', bold='DejaVuSans')

# ━━ Page dimensions ━━
PAGE_W, PAGE_H = A4
LEFT_M = 1.2 * inch
RIGHT_M = 1.2 * inch
TOP_M = 1.0 * inch
BOT_M = 1.0 * inch
CONTENT_W = PAGE_W - LEFT_M - RIGHT_M

# ━━ TocDocTemplate ━━
class TocDocTemplate(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        if hasattr(flowable, 'bookmark_name'):
            level = getattr(flowable, 'bookmark_level', 0)
            text = getattr(flowable, 'bookmark_text', '')
            key = getattr(flowable, 'bookmark_key', '')
            self.notify('TOCEntry', (level, text, self.page, key))

# ━━ Styles ━━
styles = getSampleStyleSheet()

title_style = ParagraphStyle(
    name='CoverTitle', fontName='Times New Roman', fontSize=28,
    leading=36, alignment=TA_CENTER, textColor=ACCENT,
    spaceAfter=12
)
subtitle_style = ParagraphStyle(
    name='CoverSubtitle', fontName='Times New Roman', fontSize=16,
    leading=22, alignment=TA_CENTER, textColor=TEXT_PRIMARY,
    spaceAfter=8
)
meta_style = ParagraphStyle(
    name='CoverMeta', fontName='Times New Roman', fontSize=12,
    leading=18, alignment=TA_CENTER, textColor=TEXT_MUTED,
    spaceAfter=6
)
h1_style = ParagraphStyle(
    name='H1', fontName='Times New Roman', fontSize=20,
    leading=26, alignment=TA_LEFT, textColor=ACCENT,
    spaceBefore=18, spaceAfter=12
)
h2_style = ParagraphStyle(
    name='H2', fontName='Times New Roman', fontSize=16,
    leading=22, alignment=TA_LEFT, textColor=TEXT_PRIMARY,
    spaceBefore=14, spaceAfter=8
)
h3_style = ParagraphStyle(
    name='H3', fontName='Times New Roman', fontSize=13,
    leading=18, alignment=TA_LEFT, textColor=TEXT_PRIMARY,
    spaceBefore=10, spaceAfter=6
)
body_style = ParagraphStyle(
    name='Body', fontName='Times New Roman', fontSize=11,
    leading=17, alignment=TA_JUSTIFY, textColor=TEXT_PRIMARY,
    spaceBefore=0, spaceAfter=6, firstLineIndent=24
)
body_no_indent = ParagraphStyle(
    name='BodyNoIndent', fontName='Times New Roman', fontSize=11,
    leading=17, alignment=TA_JUSTIFY, textColor=TEXT_PRIMARY,
    spaceBefore=0, spaceAfter=6
)
code_style = ParagraphStyle(
    name='Code', fontName='DejaVuSans', fontSize=9,
    leading=14, alignment=TA_LEFT, textColor=TEXT_PRIMARY,
    leftIndent=24, spaceBefore=4, spaceAfter=4,
    backColor=colors.HexColor('#f5f5f5')
)
table_header_style = ParagraphStyle(
    name='TableHeader', fontName='Times New Roman', fontSize=10,
    textColor=colors.white, alignment=TA_CENTER, leading=14
)
table_cell_style = ParagraphStyle(
    name='TableCell', fontName='Times New Roman', fontSize=10,
    textColor=TEXT_PRIMARY, alignment=TA_CENTER, leading=14
)
table_cell_left = ParagraphStyle(
    name='TableCellLeft', fontName='Times New Roman', fontSize=10,
    textColor=TEXT_PRIMARY, alignment=TA_LEFT, leading=14
)
caption_style = ParagraphStyle(
    name='Caption', fontName='Times New Roman', fontSize=10,
    leading=14, alignment=TA_CENTER, textColor=TEXT_MUTED,
    spaceBefore=3, spaceAfter=6
)

# ━━ Helper Functions ━━
def heading(text, level=0):
    key = 'h_%s' % hashlib.md5(text.encode()).hexdigest()[:8]
    st = h1_style if level == 0 else (h2_style if level == 1 else h3_style)
    p = Paragraph('<a name="%s"/><b>%s</b>' % (key, text), st)
    p.bookmark_name = text
    p.bookmark_level = level
    p.bookmark_text = text
    p.bookmark_key = key
    return p

def para(text, indent=True):
    return Paragraph(text, body_style if indent else body_no_indent)

def code_block(text):
    lines = text.strip().split('\n')
    result = []
    for line in lines:
        safe = line.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        result.append(Paragraph(safe, code_style))
    return result

def make_table(data, col_widths, has_header=True):
    table = Table(data, colWidths=col_widths, hAlign='CENTER')
    style_cmds = [
        ('GRID', (0, 0), (-1, -1), 0.5, TEXT_MUTED),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]
    if has_header:
        style_cmds.append(('BACKGROUND', (0, 0), (-1, 0), TABLE_HEADER_COLOR))
        style_cmds.append(('TEXTCOLOR', (0, 0), (-1, 0), TABLE_HEADER_TEXT))
        for i in range(1, len(data)):
            bg = TABLE_ROW_EVEN if i % 2 == 1 else TABLE_ROW_ODD
            style_cmds.append(('BACKGROUND', (0, i), (-1, i), bg))
    table.setStyle(TableStyle(style_cmds))
    return table


# ━━ Build Document ━━
output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          'Documentacion_Analizador_Lexico_PF2025.pdf')
doc = TocDocTemplate(
    output_path, pagesize=A4,
    leftMargin=LEFT_M, rightMargin=RIGHT_M,
    topMargin=TOP_M, bottomMargin=BOT_M,
    title='Analizador Lexico - Lenguaje PF2025',
    author='Instituto Tecnologico de Cd Guzman',
    creator='Z.ai',
    subject='Practica Analizador Lexico - Lenguajes y Automatas 1'
)

story = []

# ════════════════════════════════════════════════════════════════
# COVER PAGE
# ════════════════════════════════════════════════════════════════
story.append(Spacer(1, 120))
story.append(Paragraph('<b>Instituto Tecnologico de Cd Guzman</b>', subtitle_style))
story.append(Spacer(1, 8))
story.append(Paragraph('Departamento de Sistemas y Computacion', meta_style))
story.append(Spacer(1, 8))
story.append(Paragraph('Materia: Lenguajes y Automatas 1', meta_style))
story.append(Spacer(1, 8))
story.append(Paragraph('Profesor: Marco Antonio Guzman S.', meta_style))
story.append(Spacer(1, 60))

# Decorative line
line_data = [['']]
line_table = Table(line_data, colWidths=[CONTENT_W * 0.6], hAlign='CENTER')
line_table.setStyle(TableStyle([
    ('LINEBELOW', (0, 0), (-1, 0), 2, ACCENT),
    ('TOPPADDING', (0, 0), (-1, -1), 0),
    ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
]))
story.append(line_table)
story.append(Spacer(1, 40))

story.append(Paragraph('<b>Analizador Lexico</b>', title_style))
story.append(Spacer(1, 12))
story.append(Paragraph('<b>Lenguaje de Programacion PF2025</b>', subtitle_style))
story.append(Spacer(1, 12))
story.append(Paragraph('Practica Unidad 4 - Analisis Lexico y Sintactico', meta_style))
story.append(Spacer(1, 80))

# Decorative line 2
story.append(line_table)
story.append(Spacer(1, 30))
story.append(Paragraph('Programa Educativo: Ingenieria en Sistemas Computacionales', meta_style))
story.append(Spacer(1, 6))
story.append(Paragraph('Periodo: Abril 2026', meta_style))

story.append(PageBreak())

# ════════════════════════════════════════════════════════════════
# TABLE OF CONTENTS
# ════════════════════════════════════════════════════════════════
story.append(Paragraph('<b>Indice</b>', h1_style))
story.append(Spacer(1, 12))

toc = TableOfContents()
toc.levelStyles = [
    ParagraphStyle(name='TOC1', fontSize=12, leftIndent=20, fontName='Times New Roman',
                   spaceBefore=6, spaceAfter=3, leading=18, textColor=TEXT_PRIMARY),
    ParagraphStyle(name='TOC2', fontSize=11, leftIndent=40, fontName='Times New Roman',
                   spaceBefore=3, spaceAfter=2, leading=16, textColor=TEXT_MUTED),
]
story.append(toc)
story.append(PageBreak())

# ════════════════════════════════════════════════════════════════
# 1. INTRODUCCION
# ════════════════════════════════════════════════════════════════
story.append(heading('1. Introduccion', 0))
story.append(Spacer(1, 6))

story.append(para(
    'El analisis lexico constituye la primera fase del proceso de compilacion de un programa. '
    'Su funcion principal consiste en leer el codigo fuente caracter por caracter y agruparlos '
    'en unidades significativas denominadas tokens o componentes lexicos. Cada token representa '
    'una pieza fundamental del lenguaje, como pueden ser palabras reservadas, identificadores, '
    'constantes numericas, operadores o simbolos de puntuacion. Este proceso es esencial porque '
    'simplifica el trabajo de las fases posteriores del compilador, ya que estas reciben una '
    'secuencia de tokens bien definida en lugar de texto crudo, lo cual facilita enormemente '
    'el analisis sintactico y semantico.'
))
story.append(para(
    'En el contexto de la materia de Lenguajes y Automatas 1 del Instituto Tecnologico de '
    'Cd Guzman, se ha desarrollado un analizador lexico para el lenguaje de programacion PF2025, '
    'un lenguaje educativo disenado para practicar los conceptos fundamentales de la teoria de '
    'automatas y la compilacion. Este lenguaje soporta declaracion de variables de tres tipos '
    'de datos (enteros, cadenas y booleanos), operaciones aritmeticas basicas, entrada y salida '
    'de datos, estructuras condicionales y ciclos. El programa fuente se escribe utilizando '
    'palabras en espanol, lo cual lo hace mas accesible para los estudiantes hispanohablantes.'
))
story.append(para(
    'El objetivo de esta practica es implementar un analizador lexico capaz de leer un archivo '
    'fuente escrito en PF2025, eliminar comentarios y espacios innecesarios, reconocer todos los '
    'tokens validos del lenguaje, detectar errores lexicos e indicar la linea donde se '
    'encuentran, y generar los archivos de salida requeridos: el codigo depurado (.dep), la '
    'tabla de simbolos (.tab) y la lista de tokens (.tok). El analizador se ha desarrollado '
    'en el lenguaje de programacion Python, aprovechando su facilidad para el manejo de cadenas '
    'de texto y expresiones regulares.'
))

# ════════════════════════════════════════════════════════════════
# 2. DESCRIPCION DEL LENGUAJE PF2025
# ════════════════════════════════════════════════════════════════
story.append(heading('2. Descripcion del Lenguaje PF2025', 0))
story.append(Spacer(1, 6))

story.append(heading('2.1 Estructura General', 1))
story.append(para(
    'El lenguaje de programacion PF2025 es un lenguaje educativo cuya estructura se divide en '
    'tres secciones principales: el encabezado, la seccion de declaracion de variables y el '
    'cuerpo del programa. El encabezado comienza con la palabra reservada <b>pf2025</b> seguida '
    'del nombre del programa, lo cual identifica de manera unica cada programa fuente. '
    'La seccion de declaracion se inicia con la palabra reservada <b>decl</b> y permite '
    'definir variables de tres tipos de datos fundamentales: enteros (Ent), cadenas (cad) y '
    'booleanos (Bool). Finalmente, el cuerpo del programa esta delimitado por las palabras '
    'reservadas <b>inicio</b> y <b>fin</b>, y contiene todas las instrucciones que el programa '
    'ejecutara de manera secuencial.'
))
story.append(para(
    'Un aspecto importante del lenguaje PF2025 es que es sensible a mayusculas y minusculas. '
    'Esto significa que <b>inicio</b> es una palabra reservada que marca el inicio del cuerpo '
    'del programa, mientras que <b>Inicio</b> o <b>INICIO</b> se interpretarian como '
    'identificadores distintos y no como palabras reservadas. Esta caracteristica es fundamental '
    'para que los estudiantes comprendan la importancia de la distincion entre mayusculas y '
    'minusculas en los lenguajes de programacion reales como Java o C++.'
))

story.append(heading('2.2 Tipos de Datos', 1))
story.append(para(
    'El lenguaje PF2025 soporta tres tipos de datos primitivos que cubren las necesidades '
    'basicas de la programacion. El tipo <b>Ent</b> representa valores enteros, tanto positivos '
    'como negativos, y permite realizar operaciones aritmeticas como suma, resta, multiplicacion '
    'y division. El tipo <b>cad</b> permite almacenar cadenas de caracteres (texto) entre '
    'comillas dobles, y es utilizado para manejar mensajes y datos alfanumericos. El tipo '
    '<b>Bool</b> representa valores logicos que pueden ser <b>true</b> (verdadero) o '
    '<b>false</b> (falso), utiles para evaluaciones condicionales y control de flujo. Al '
    'declarar una variable, esta se inicializa automaticamente con un valor por defecto: 0 '
    'para enteros, cadena vacia para cadenas y false para booleanos.'
))

story.append(heading('2.3 Instrucciones del Lenguaje', 1))
story.append(para(
    'El lenguaje PF2025 ofrece un conjunto completo de instrucciones que permiten realizar '
    'operaciones de entrada, salida, asignacion y control de flujo. Las instrucciones de '
    'entrada son <b>leerdig</b> (lee un entero del teclado), <b>leercad</b> (lee una cadena) '
    'y las instrucciones de salida son <b>impdig</b> (imprime un entero), <b>impcad</b> '
    '(imprime una cadena) e <b>impBool</b> (imprime un booleano). La asignacion se realiza '
    'mediante el operador <b>:=</b>, que almacena el resultado de una expresion en una variable. '
    'El lenguaje soporta expresiones condicionales con <b>if...then...end</b> y ciclos con '
    '<b>while...do...end</b>. Los operadores aritmeticos disponibles son suma (+), resta (-), '
    'multiplicacion (*) y division (/).'
))

# ════════════════════════════════════════════════════════════════
# 3. EXPRESIONES REGULARES
# ════════════════════════════════════════════════════════════════
story.append(heading('3. Expresiones Regulares', 0))
story.append(Spacer(1, 6))

story.append(para(
    'Las expresiones regulares (ER) son la herramienta fundamental para definir los patrones '
    'que el analizador lexico debe reconocer en el codigo fuente. Cada token del lenguaje '
    'PF2025 se describe mediante una expresion regular que especifica exactamente que '
    'secuencia de caracteres forma un lexema valido para ese token. A continuacion se presenta '
    'la definicion formal de las expresiones regulares para cada categoria de token, las cuales '
    'fueron implementadas directamente en el codigo Python del analizador lexico utilizando '
    'condiciones secuenciales y la funcion de busqueda de caracteres.'
))

story.append(heading('3.1 Definiciones Basicas', 1))
story.append(para(
    'Antes de definir las expresiones regulares para cada token, se establecen las definiciones '
    'basicas de los atomos que componen los lexemas del lenguaje. Estas definiciones basicas '
    'son los bloques constructores sobre los cuales se construyen expresiones mas complejas. '
    'Es importante notar que estas definiciones son consistentes con la teoria de automatas '
    'establecida en el curso y siguen las convenciones del algebra regular.', indent=False
))

# Table of basic ER definitions
er_basic_data = [
    [Paragraph('<b>Simbolo</b>', table_header_style),
     Paragraph('<b>Expresion Regular</b>', table_header_style),
     Paragraph('<b>Descripcion</b>', table_header_style)],
    [Paragraph('letra', table_cell_style),
     Paragraph('[a-z] | [A-Z]', table_cell_style),
     Paragraph('Cualquier letra minuscula o mayuscula del alfabeto ingles', table_cell_left)],
    [Paragraph('digito', table_cell_style),
     Paragraph('[0-9]', table_cell_style),
     Paragraph('Cualquier digito decimal del 0 al 9', table_cell_left)],
    [Paragraph('alfanumerico', table_cell_style),
     Paragraph('letra | digito', table_cell_style),
     Paragraph('Union de letras y digitos', table_cell_left)],
]
story.append(Spacer(1, 12))
story.append(make_table(er_basic_data, [CONTENT_W*0.18, CONTENT_W*0.28, CONTENT_W*0.54]))
story.append(Paragraph('Tabla 1. Definiciones basicas de expresiones regulares', caption_style))
story.append(Spacer(1, 12))

story.append(heading('3.2 Expresiones Regulares por Token', 1))
story.append(para(
    'A continuacion se detallan las expresiones regulares para cada uno de los tokens que el '
    'analizador lexico reconoce en el lenguaje PF2025. Estas expresiones regulares son la base '
    'sobre la cual se implemento la logica de reconocimiento de tokens en el codigo Python.'
))

er_token_data = [
    [Paragraph('<b>Token</b>', table_header_style),
     Paragraph('<b>Expresion Regular</b>', table_header_style),
     Paragraph('<b>Ejemplo</b>', table_header_style)],
    [Paragraph('PROG', table_cell_style),
     Paragraph('pf2025', table_cell_style),
     Paragraph('pf2025', table_cell_left)],
    [Paragraph('DECL', table_cell_style),
     Paragraph('decl', table_cell_style),
     Paragraph('decl', table_cell_left)],
    [Paragraph('INICIO', table_cell_style),
     Paragraph('inicio', table_cell_style),
     Paragraph('inicio', table_cell_left)],
    [Paragraph('FIN', table_cell_style),
     Paragraph('fin', table_cell_style),
     Paragraph('fin', table_cell_left)],
    [Paragraph('END', table_cell_style),
     Paragraph('end', table_cell_style),
     Paragraph('end', table_cell_left)],
    [Paragraph('TIPO', table_cell_style),
     Paragraph('Ent | cad | Bool | booleano', table_cell_style),
     Paragraph('Ent, cad, Bool', table_cell_left)],
    [Paragraph('LEERDIG', table_cell_style),
     Paragraph('leerdig', table_cell_style),
     Paragraph('leerdig', table_cell_left)],
    [Paragraph('LEERCAD', table_cell_style),
     Paragraph('leercad', table_cell_style),
     Paragraph('leercad', table_cell_left)],
    [Paragraph('IMPDIG', table_cell_style),
     Paragraph('impdig', table_cell_style),
     Paragraph('impdig', table_cell_left)],
    [Paragraph('IMPCAD', table_cell_style),
     Paragraph('impcad', table_cell_style),
     Paragraph('impcad', table_cell_left)],
    [Paragraph('IMPBOOL', table_cell_style),
     Paragraph('impBool', table_cell_style),
     Paragraph('impBool', table_cell_left)],
    [Paragraph('CTE_BOOL', table_cell_style),
     Paragraph('true | false', table_cell_style),
     Paragraph('true, false', table_cell_left)],
    [Paragraph('id', table_cell_style),
     Paragraph('letra(letra|digito)*', table_cell_style),
     Paragraph('resultado, a, nombre', table_cell_left)],
    [Paragraph('CENT', table_cell_style),
     Paragraph('digito+', table_cell_style),
     Paragraph('5, 0, 2010', table_cell_left)],
    [Paragraph('CAD_LIT', table_cell_style),
     Paragraph('"(caracter)*"', table_cell_style),
     Paragraph('"Hola mundo"', table_cell_left)],
    [Paragraph('ASIG', table_cell_style),
     Paragraph(':=', table_cell_style),
     Paragraph(':=', table_cell_left)],
    [Paragraph('MAS', table_cell_style),
     Paragraph('+', table_cell_style),
     Paragraph('+', table_cell_left)],
    [Paragraph('MENOS', table_cell_style),
     Paragraph('-', table_cell_style),
     Paragraph('-', table_cell_left)],
    [Paragraph('MUL', table_cell_style),
     Paragraph('*', table_cell_style),
     Paragraph('*', table_cell_left)],
    [Paragraph('DIV', table_cell_style),
     Paragraph('/', table_cell_style),
     Paragraph('/', table_cell_left)],
    [Paragraph('PAREN', table_cell_style),
     Paragraph('(', table_cell_style),
     Paragraph('(', table_cell_left)],
    [Paragraph('TESIS', table_cell_style),
     Paragraph(')', table_cell_style),
     Paragraph(')', table_cell_left)],
    [Paragraph('PC', table_cell_style),
     Paragraph(';', table_cell_style),
     Paragraph(';', table_cell_left)],
    [Paragraph('COMA', table_cell_style),
     Paragraph(',', table_cell_style),
     Paragraph(',', table_cell_left)],
    [Paragraph('IGUAL', table_cell_style),
     Paragraph('=', table_cell_style),
     Paragraph('=', table_cell_left)],
]
story.append(Spacer(1, 12))
story.append(make_table(er_token_data, [CONTENT_W*0.18, CONTENT_W*0.37, CONTENT_W*0.45]))
story.append(Paragraph('Tabla 2. Expresiones regulares por token del lenguaje PF2025', caption_style))
story.append(Spacer(1, 12))

story.append(heading('3.3 Expresion Regular para Comentarios', 1))
story.append(para(
    'Los comentarios en el lenguaje PF2025 se definen mediante la expresion regular '
    '<b>/* (caracter)* */</b>, lo que significa que un comentario comienza con la secuencia '
    'de apertura /* y termina con la secuencia de cierre */, pudiendo contener cualquier '
    'caracter intermedio, incluyendo saltos de linea. Estos comentarios son de tipo multilinea '
    'y pueden extenderse a lo largo de varias lineas del codigo fuente. El analizador lexico '
    'elimina estos comentarios durante la fase de depuracion, por lo que no generan ningun '
    'token en la salida. Esta eliminacion es importante porque los comentarios son informacion '
    'destinada al programador y no deben afectar el analisis sintactico posterior.'
))

# ════════════════════════════════════════════════════════════════
# 4. AUTOMATA FINITO DETERMINISTA (AFD)
# ════════════════════════════════════════════════════════════════
story.append(heading('4. Automata Finito Determinista (AFD)', 0))
story.append(Spacer(1, 6))

story.append(para(
    'El Automata Finito Determinista (AFD) es un modelo matematico que permite reconocer '
    'las expresiones regulares definidas para cada token del lenguaje. Un AFD se define como '
    'una quintupla (Q, Sigma, delta, q0, F) donde Q es el conjunto finito de estados, Sigma '
    'es el alfabeto de entrada, delta es la funcion de transicion, q0 es el estado inicial '
    'y F es el conjunto de estados de aceptacion. Para el lenguaje PF2025, se diseno un AFD '
    'que es capaz de reconocer identifiers, constantes enteras, palabras reservadas, operadores '
    'y cadenas literales mediante transiciones deterministas entre estados.'
))

story.append(heading('4.1 AFD para Identificadores y Palabras Reservadas', 1))
story.append(para(
    'El AFD para reconocer identificadores y palabras reservadas comparte la misma estructura '
    'porque las palabras reservadas son un subconjunto finito de los identificadores validos. '
    'El automata comienza en el estado q0 (estado inicial). Si lee una letra (a-z o A-Z), '
    'transiciona al estado q1 (estado de aceptacion para identificadores). Desde el estado q1, '
    'si lee otra letra o un digito, permanece en q1, ya que los identificadores pueden tener '
    'cualquier longitud. Si lee cualquier otro caracter, el automata se detiene y acepta el '
    'lexema formado hasta ese momento como un identificador. Posteriormente, el analizador '
    'verifica si el lexema coincide con alguna palabra reservada en la tabla de palabras '
    'reservadas, en cuyo caso se le asigna el token correspondiente a la palabra reservada '
    'en lugar del token generico de identificador.'
))

story.append(para(
    'La definicion formal del AFD para identificadores es: Q = {q0, q1}, Sigma = {a-z, A-Z, '
    '0-9}, q0 = estado inicial, F = {q1}. La funcion de transicion delta es: delta(q0, letra) '
    '= q1; delta(q1, letra) = q1; delta(q1, digito) = q1. En forma de diagrama de transiciones, '
    'el estado q0 tiene una flecha de entrada (marca de estado inicial) y una transicion con '
    'etiqueta "letra" hacia q1. El estado q1 tiene un circulo doble (marca de estado de '
    'aceptacion) y una transicion con etiqueta "letra|digito" que vuelve a si mismo. Cualquier '
    'otro caracter que no sea letra o digito detiene el automata y produce la aceptacion del '
    'lexema leido hasta ese punto.', indent=False
))

story.append(heading('4.2 AFD para Constantes Enteras', 1))
story.append(para(
    'El automata para constantes enteras es mas sencillo que el de los identificadores. '
    'Comienza en el estado q0 y si lee un digito (0-9), transiciona al estado q1 (estado de '
    'aceptacion). Desde q1, si lee otro digito, permanece en q1. Cuando lee un caracter que no '
    'es digito, el automata se detiene y acepta la secuencia de digitos como una constante '
    'entera. La definicion formal es: Q = {q0, q1}, Sigma = {0-9}, q0 = estado inicial, '
    'F = {q1}. La funcion de transicion es: delta(q0, digito) = q1; delta(q1, digito) = q1. '
    'Este automata reconoce cualquier secuencia de uno o mas digitos, como 0, 5, 123, '
    '2026, etc.', indent=False
))

story.append(heading('4.3 AFD para Cadenas Literales', 1))
story.append(para(
    'El automata para cadenas literales reconoce secuencias de caracteres encerradas entre '
    'comillas dobles. Su definicion es: Q = {q0, q1, q2}, donde q0 es el estado inicial, '
    'q1 es el estado donde se leen los caracteres dentro de la cadena y q2 es el estado de '
    'aceptacion. La funcion de transicion es: delta(q0, ") = q1 (abrir comilla), delta(q1, '
    'caracter) = q1 (cualquier caracter excepto comilla), delta(q1, ") = q2 (cerrar comilla). '
    'El estado de aceptacion es q2, lo que significa que solo se aceptan cadenas que tienen '
    'tanto comilla de apertura como de cierre. Si el automata llega al final del archivo sin '
    'encontrar la comilla de cierre, se genera un error lexico indicando que la cadena esta '
    'incompleta.', indent=False
))

story.append(heading('4.4 AFD General para el Analizador Lexico', 1))
story.append(para(
    'El AFD general del analizador lexico combina todos los automatas individuales en un '
    'automata maestro que determina, a partir del primer caracter de cada lexema, que tipo '
    'de token se esta leyendo. La logica del automata general es la siguiente: si el primer '
    'caracter es una letra, se activa el AFD de identificadores/palabras reservadas. Si es un '
    'digito, se activa el AFD de constantes enteras. Si es una comilla doble, se activa el AFD '
    'de cadenas literales. Si es el caracter ":" seguido de "=", se reconoce el operador de '
    'asignacion (:=). Si es cualquier otro simbolo de operador (+, -, *, /, (, ), ;, ,, =), '
    'se reconoce directamente como el operador correspondiente. Si el caracter no coincide con '
    'ninguno de los patrones anteriores, se reporta como error lexico indicando el simbolo no '
    'reconocido y la linea donde se encontro.'
))

# ════════════════════════════════════════════════════════════════
# 5. GRAMATICAS
# ════════════════════════════════════════════════════════════════
story.append(heading('5. Gramaticas del Lenguaje', 0))
story.append(Spacer(1, 6))

story.append(para(
    'Las gramaticas libres de contexto definen la sintaxis del lenguaje PF2025 y establecen '
    'las reglas que determinan cuales secuencias de tokens forman programas validos. En esta '
    'seccion se presentan las gramaticas regulares que definen los componentes lexico del '
    'lenguaje (tokens), las cuales son reconocidas directamente por el analizador lexico. '
    'Estas gramaticas se expresan utilizando la notacion BNF (Backus-Naur Form), donde los '
    'simbolos no terminales se encierran entre angulos y los simbolos terminales se representan '
    'de manera literal o mediante sus expresiones regulares asociadas.'
))

story.append(heading('5.1 Gramatica de Unidades Lexicas Basicas', 1))
grammar_basic = [
    [Paragraph('<b>No Terminal</b>', table_header_style),
     Paragraph('<b>Produccion</b>', table_header_style)],
    [Paragraph('&lt;digito&gt;', table_cell_style),
     Paragraph('0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9', table_cell_left)],
    [Paragraph('&lt;letra&gt;', table_cell_style),
     Paragraph('a | b | ... | z | A | B | ... | Z', table_cell_left)],
    [Paragraph('&lt;alfanumerico&gt;', table_cell_style),
     Paragraph('&lt;digito&gt; | &lt;letra&gt;', table_cell_left)],
]
story.append(Spacer(1, 12))
story.append(make_table(grammar_basic, [CONTENT_W*0.28, CONTENT_W*0.72]))
story.append(Paragraph('Tabla 3. Gramatica de unidades lexicas basicas', caption_style))
story.append(Spacer(1, 12))

story.append(heading('5.2 Gramatica de Tokens', 1))
grammar_token = [
    [Paragraph('<b>No Terminal</b>', table_header_style),
     Paragraph('<b>Produccion</b>', table_header_style)],
    [Paragraph('&lt;id&gt;', table_cell_style),
     Paragraph('&lt;letra&gt; | &lt;letra&gt;&lt;resto_id&gt;', table_cell_left)],
    [Paragraph('&lt;resto_id&gt;', table_cell_style),
     Paragraph('&lt;alfanumerico&gt; | &lt;alfanumerico&gt;&lt;resto_id&gt;', table_cell_left)],
    [Paragraph('&lt;cte_num&gt;', table_cell_style),
     Paragraph('&lt;digito&gt; | &lt;cte_num&gt;&lt;digito&gt;', table_cell_left)],
    [Paragraph('&lt;cad_lit&gt;', table_cell_style),
     Paragraph('"(caracter)*"', table_cell_left)],
    [Paragraph('&lt;p_reservada&gt;', table_cell_style),
     Paragraph('pf2025 | decl | inicio | fin | end | if | then | do | while | leerdig | leercad | impdig | impcad | impBool | true | false', table_cell_left)],
    [Paragraph('&lt;tipo&gt;', table_cell_style),
     Paragraph('Ent | cad | Bool | booleano', table_cell_left)],
    [Paragraph('&lt;s_simple&gt;', table_cell_style),
     Paragraph('; | , | + | - | * | ( | ) | =', table_cell_left)],
    [Paragraph('&lt;s_doble&gt;', table_cell_style),
     Paragraph(':=', table_cell_left)],
]
story.append(Spacer(1, 12))
story.append(make_table(grammar_token, [CONTENT_W*0.22, CONTENT_W*0.78]))
story.append(Paragraph('Tabla 4. Gramatica de tokens del lenguaje PF2025', caption_style))
story.append(Spacer(1, 12))

story.append(heading('5.3 Gramatica de la Estructura del Programa', 1))
story.append(para(
    'La gramatica de la estructura del programa define como se combinan los tokens para '
    'formar un programa completo en PF2025. Esta gramatica sera utilizada en la fase de '
    'analisis sintactico, pero se presenta aqui como referencia para comprender el contexto '
    'en el que opera el analizador lexico. La estructura general es: un programa comienza con '
    'la palabra reservada pf2025 seguida de un identificador (nombre del programa), luego viene '
    'la seccion de declaracion opcional (iniciada con decl), y finalmente el cuerpo del '
    'programa delimitado por inicio y fin, que contiene una lista de sentencias.'
))
grammar_prog = [
    [Paragraph('<b>No Terminal</b>', table_header_style),
     Paragraph('<b>Produccion</b>', table_header_style)],
    [Paragraph('&lt;programa&gt;', table_cell_style),
     Paragraph('pf2025 &lt;id&gt; &lt;seccion_decl&gt; &lt;cuerpo&gt;', table_cell_left)],
    [Paragraph('&lt;seccion_decl&gt;', table_cell_style),
     Paragraph('decl &lt;lista_decl&gt; | vacio', table_cell_left)],
    [Paragraph('&lt;lista_decl&gt;', table_cell_style),
     Paragraph('&lt;declaracion&gt; | &lt;declaracion&gt; &lt;lista_decl&gt;', table_cell_left)],
    [Paragraph('&lt;declaracion&gt;', table_cell_style),
     Paragraph('&lt;tipo&gt; &lt;lista_id&gt; ;', table_cell_left)],
    [Paragraph('&lt;cuerpo&gt;', table_cell_style),
     Paragraph('inicio &lt;lista_sentencias&gt; fin', table_cell_left)],
    [Paragraph('&lt;lista_sentencias&gt;', table_cell_style),
     Paragraph('&lt;sentencia&gt; | &lt;sentencia&gt; &lt;lista_sentencias&gt;', table_cell_left)],
    [Paragraph('&lt;sentencia&gt;', table_cell_style),
     Paragraph('&lt;asignacion&gt; | &lt;entrada_salida&gt; | &lt;condicional&gt; | &lt;ciclo&gt;', table_cell_left)],
    [Paragraph('&lt;asignacion&gt;', table_cell_style),
     Paragraph('&lt;id&gt; := &lt;expresion&gt; ;', table_cell_left)],
]
story.append(Spacer(1, 12))
story.append(make_table(grammar_prog, [CONTENT_W*0.25, CONTENT_W*0.75]))
story.append(Paragraph('Tabla 5. Gramatica de la estructura del programa PF2025', caption_style))
story.append(Spacer(1, 12))

# ════════════════════════════════════════════════════════════════
# 6. IMPLEMENTACION
# ════════════════════════════════════════════════════════════════
story.append(heading('6. Implementacion del Analizador Lexico', 0))
story.append(Spacer(1, 6))

story.append(heading('6.1 Lenguaje de Implementacion', 1))
story.append(para(
    'El analizador lexico se implemento en el lenguaje de programacion Python 3, utilizando '
    'unicamente la biblioteca estandar (sin dependencias externas). Python fue seleccionado por '
    'su simplicidad sintactica, su excelente manejo de cadenas de texto y su amplia '
    'documentacion. Las principales bibliotecas utilizadas fueron: <b>re</b> para operaciones '
    'con expresiones regulares (limpieza de espacios multiples), <b>os</b> para el manejo de '
    'rutas de archivos, y estructuras de datos nativas como diccionarios para las tablas de '
    'palabras reservadas y operadores. El codigo se organizo en una clase orientada a objetos '
    'llamada <b>AnalizadorLexico</b>, que encapsula toda la funcionalidad del analizador y '
    'facilita su mantenimiento y extension.'
))

story.append(heading('6.2 Estructura del Programa', 1))
story.append(para(
    'El programa se divide en una clase principal llamada AnalizadorLexico que contiene los '
    'siguientes metodos fundamentales, cada uno responsable de una etapa especifica del '
    'proceso de analisis lexico. Esta organizacion modular permite comprender facilmente cada '
    'fase del proceso y facilita la depuracion y extension del codigo.'
))

impl_data = [
    [Paragraph('<b>Metodo</b>', table_header_style),
     Paragraph('<b>Descripcion</b>', table_header_style)],
    [Paragraph('leer_archivo()', table_cell_left),
     Paragraph('Lee el archivo progfte.txt y almacena las lineas en memoria', table_cell_left)],
    [Paragraph('depurar_codigo()', table_cell_left),
     Paragraph('Elimina comentarios /* */ y limpia espacios/tabuladores', table_cell_left)],
    [Paragraph('generar_dep()', table_cell_left),
     Paragraph('Escribe el codigo depurado al archivo progfte.dep', table_cell_left)],
    [Paragraph('analizar()', table_cell_left),
     Paragraph('Recorre el codigo depurado y clasifica cada lexema en su token', table_cell_left)],
    [Paragraph('generar_tab()', table_cell_left),
     Paragraph('Genera la tabla de simbolos en progfte.tab', table_cell_left)],
    [Paragraph('generar_tok()', table_cell_left),
     Paragraph('Genera la lista de tokens con renglones en progfte.tok', table_cell_left)],
    [Paragraph('mostrar_resultados()', table_cell_left),
     Paragraph('Imprime en consola la tabla y lista de tokens', table_cell_left)],
]
story.append(Spacer(1, 12))
story.append(make_table(impl_data, [CONTENT_W*0.28, CONTENT_W*0.72]))
story.append(Paragraph('Tabla 6. Metodos de la clase AnalizadorLexico', caption_style))
story.append(Spacer(1, 12))

story.append(heading('6.3 Tabla de Tokens Implementada', 1))
story.append(para(
    'A continuacion se presenta la tabla completa de tokens que el analizador lexico reconoce, '
    'con sus codigos numericos asignados. Los codigos se organizaron por rangos para facilitar '
    'su identificacion: el rango 100-199 para palabras reservadas del programa, 200-299 para '
    'tipos de datos, 300-399 para instrucciones de entrada/salida, 400-499 para constantes '
    'booleanas, 500-599 para operadores y simbolos, 600-699 para identificadores, 700-799 '
    'para constantes enteras y 800-899 para cadenas literales.'
))

token_data = [
    [Paragraph('<b>Lexema</b>', table_header_style),
     Paragraph('<b>Token</b>', table_header_style),
     Paragraph('<b>Codigo</b>', table_header_style),
     Paragraph('<b>Tipo</b>', table_header_style)],
    [Paragraph('pf2025', table_cell_style), Paragraph('PROG', table_cell_style),
     Paragraph('100', table_cell_style), Paragraph('Pal. Reservada', table_cell_style)],
    [Paragraph('decl', table_cell_style), Paragraph('DECL', table_cell_style),
     Paragraph('101', table_cell_style), Paragraph('Pal. Reservada', table_cell_style)],
    [Paragraph('inicio', table_cell_style), Paragraph('INICIO', table_cell_style),
     Paragraph('102', table_cell_style), Paragraph('Pal. Reservada', table_cell_style)],
    [Paragraph('fin', table_cell_style), Paragraph('FIN', table_cell_style),
     Paragraph('103', table_cell_style), Paragraph('Pal. Reservada', table_cell_style)],
    [Paragraph('Ent/cad/Bool', table_cell_style), Paragraph('TIPO', table_cell_style),
     Paragraph('200', table_cell_style), Paragraph('Tipo de dato', table_cell_style)],
    [Paragraph('leerdig', table_cell_style), Paragraph('LEERDIG', table_cell_style),
     Paragraph('300', table_cell_style), Paragraph('Entrada', table_cell_style)],
    [Paragraph('leercad', table_cell_style), Paragraph('LEERCAD', table_cell_style),
     Paragraph('301', table_cell_style), Paragraph('Entrada', table_cell_style)],
    [Paragraph('impdig', table_cell_style), Paragraph('IMPDIG', table_cell_style),
     Paragraph('302', table_cell_style), Paragraph('Salida', table_cell_style)],
    [Paragraph('impcad', table_cell_style), Paragraph('IMPCAD', table_cell_style),
     Paragraph('303', table_cell_style), Paragraph('Salida', table_cell_style)],
    [Paragraph('impBool', table_cell_style), Paragraph('IMPBOOL', table_cell_style),
     Paragraph('304', table_cell_style), Paragraph('Salida', table_cell_style)],
    [Paragraph('true/false', table_cell_style), Paragraph('CTE_BOOL', table_cell_style),
     Paragraph('400/401', table_cell_style), Paragraph('Constante', table_cell_style)],
    [Paragraph(';  ,  :=  + - * /', table_cell_style), Paragraph('PC/COMA/...', table_cell_style),
     Paragraph('500-509', table_cell_style), Paragraph('Operador', table_cell_style)],
    [Paragraph('letra(letra|dig)*', table_cell_style), Paragraph('id', table_cell_style),
     Paragraph('600+', table_cell_style), Paragraph('Identificador', table_cell_style)],
    [Paragraph('digito+', table_cell_style), Paragraph('CENT', table_cell_style),
     Paragraph('700+', table_cell_style), Paragraph('Constante entera', table_cell_style)],
    [Paragraph('"..."', table_cell_style), Paragraph('CAD_LIT', table_cell_style),
     Paragraph('800+', table_cell_style), Paragraph('Cadena literal', table_cell_style)],
]
story.append(Spacer(1, 12))
story.append(make_table(token_data, [CONTENT_W*0.28, CONTENT_W*0.22, CONTENT_W*0.18, CONTENT_W*0.32]))
story.append(Paragraph('Tabla 7. Tabla completa de tokens del lenguaje PF2025', caption_style))
story.append(Spacer(1, 12))

story.append(heading('6.4 Algoritmo Principal del Analizador', 1))
story.append(para(
    'El algoritmo principal del analizador lexico opera de manera secuencial sobre cada linea '
    'del codigo depurado. Para cada linea, mantiene un puntero de posicion que avanza a traves '
    'de los caracteres. En cada posicion, el algoritmo determina el tipo de lexema que comienza '
    'en esa posicion aplicando las siguientes reglas de prioridad: primero verifica si es un '
    'espacio en blanco (se salta), luego si es el inicio de una cadena literal (comilla doble), '
    'despues si es un operador de dos caracteres (:=), seguido de operadores de un caracter, '
    'luego numeros enteros, y finalmente identificadores o palabras reservadas. Si ningun '
    'patron coincide, se reporta un error lexico con la linea correspondiente. Esta estrategia '
    'de analisis descendente garantiza que cada lexema se clasifique correctamente y que los '
    'operadores de dos caracteres se reconozcan antes que sus componentes individuales.'
))

# ════════════════════════════════════════════════════════════════
# 7. ARCHIVOS DE SALIDA
# ════════════════════════════════════════════════════════════════
story.append(heading('7. Archivos de Salida Generados', 0))
story.append(Spacer(1, 6))

story.append(heading('7.1 progfte.txt - Programa Fuente', 1))
story.append(para(
    'El archivo progfte.txt contiene el programa fuente escrito en el lenguaje PF2025 que '
    'el analizador lexico procesara. Este archivo incluye un programa de ejemplo que realiza '
    'operaciones aritmeticas basicas (suma, resta, multiplicacion y division), lectura y '
    'escritura de datos, manejo de variables enteras, cadenas y booleanas, y un error lexico '
    'intencional (el simbolo @) para demostrar la capacidad de deteccion de errores del '
    'analizador. El programa fuente contiene comentarios multilinea que son eliminados durante '
    'la fase de depuracion. A continuacion se muestra el contenido del programa fuente completo.'
))

progfte_content = (
    'pf2025 EjemploCalculadora<br/>'
    'decl<br/>'
    '/* Comentario de linea: Declaracion de variables enteras */<br/>'
    'Ent a, b, resultado;<br/>'
    'cad nombreUsuario;<br/>'
    'Bool esValido, terminado;<br/>'
    'inicio<br/>'
    '/* Solicitar datos al usuario */<br/>'
    'impcad("Ingrese el primer numero");<br/>'
    'leerdig(a);<br/>'
    '...<br/>'
    'resultado := a @ b;  /* Error lexico intencional */<br/>'
    'fin'
)
story.extend(code_block(progfte_content))
story.append(Spacer(1, 8))

story.append(heading('7.2 progfte.dep - Codigo Depurado', 1))
story.append(para(
    'El archivo progfte.dep contiene el codigo fuente depurado, es decir, el resultado de '
    'eliminar todos los comentarios del tipo /* ... */, asi como los espacios multiples, '
    'tabuladores y espacios innecesarios antes de simbolos de puntuacion. Este archivo '
    'representa el codigo fuente limpio que el analizador lexico utiliza para realizar el '
    'reconocimiento de tokens. La depuracion es un paso fundamental porque garantiza que los '
    'comentarios y el formato del codigo no interfieran con el proceso de analisis lexico. '
    'El programa depurado conserva la estructura original del programa (numero de lineas y '
    'orden de las instrucciones) pero con un formato limpio y consistente.'
))

story.append(heading('7.3 progfte.tab - Tabla de Simbolos', 1))
story.append(para(
    'La tabla de simbolos (progfte.tab) es una estructura de datos que almacena cada simbolo '
    'unico encontrado en el programa fuente, junto con su lexema, el nombre del token al que '
    'pertenece y un codigo de referencia numerico. Esta tabla no contiene entradas duplicadas: '
    'cada lexema aparece una sola vez, independientemente de cuantas veces se utilice en el '
    'programa. La tabla de simbolos es fundamental para las fases posteriores del compilador '
    '(analisis sintactico y semantico) porque permite consultar rapidamente la informacion '
    'asociada a cada identificador, como su tipo de dato, su ambito y su posicion en memoria. '
    'En el programa de ejemplo se registraron 36 simbolos unicos, incluyendo palabras '
    'reservadas, identificadores, operadores, constantes y cadenas literales.'
))

story.append(heading('7.4 progfte.tok - Lista de Tokens', 1))
story.append(para(
    'La lista de tokens (progfte.tok) contiene la secuencia completa de tokens reconocidos '
    'por el analizador lexico, en el orden en que aparecen en el programa fuente. Para cada '
    'token se registra el numero de renglon donde aparece, el lexema (texto exacto), el '
    'codigo numerico del token y el nombre del token. Ademas, al final del archivo se '
    'incluyen los errores lexicos detectados con su renglon correspondiente. En el programa '
    'de ejemplo se reconocieron 133 tokens y se detecto 1 error lexico: el simbolo @ en la '
    'linea 32, que no pertenece al vocabulario del lenguaje PF2025. Esta lista es la salida '
    'principal del analizador lexico y servira como entrada para la fase de analisis '
    'sintactico.'
))

# ════════════════════════════════════════════════════════════════
# 8. PRUEBAS Y RESULTADOS
# ════════════════════════════════════════════════════════════════
story.append(heading('8. Pruebas y Resultados', 0))
story.append(Spacer(1, 6))

story.append(para(
    'El analizador lexico fue probado con el programa fuente de ejemplo que se presento '
    'anteriormente. El programa contiene una variedad de elementos que permiten verificar '
    'el correcto funcionamiento de todas las funcionalidades del analizador: declaracion de '
    'variables de los tres tipos de datos (Ent, cad, Bool), asignacion de variables con el '
    'operador :=, operaciones aritmeticas con los cuatro operadores basicos, instrucciones de '
    'entrada (leerdig, leercad) y salida (impdig, impcad), constantes booleanas (true), '
    'cadenas literales entre comillas dobles, y un error lexico intencional (simbolo @) para '
    'verificar la deteccion de errores.'
))

results_data = [
    [Paragraph('<b>Metrica</b>', table_header_style),
     Paragraph('<b>Resultado</b>', table_header_style)],
    [Paragraph('Lineas del programa fuente', table_cell_left),
     Paragraph('33 lineas', table_cell_style)],
    [Paragraph('Lineas del programa depurado', table_cell_left),
     Paragraph('29 lineas (sin comentarios)', table_cell_style)],
    [Paragraph('Simbolos en tabla de simbolos', table_cell_left),
     Paragraph('36 simbolos unicos', table_cell_style)],
    [Paragraph('Total de tokens reconocidos', table_cell_left),
     Paragraph('133 tokens', table_cell_style)],
    [Paragraph('Errores lexicos detectados', table_cell_left),
     Paragraph('1 error (simbolo @ en linea 32)', table_cell_style)],
    [Paragraph('Palabras reservadas reconocidas', table_cell_left),
     Paragraph('pf2025, decl, inicio, fin, Ent, cad, Bool, true, impcad, impdig, leerdig, leercad', table_cell_left)],
    [Paragraph('Identificadores registrados', table_cell_left),
     Paragraph('EjemploCalculadora, a, b, resultado, nombreUsuario, esValido, terminado (7 ids)', table_cell_left)],
]
story.append(Spacer(1, 12))
story.append(make_table(results_data, [CONTENT_W*0.45, CONTENT_W*0.55]))
story.append(Paragraph('Tabla 8. Resultados de la ejecucion del analizador lexico', caption_style))
story.append(Spacer(1, 12))

story.append(para(
    'Los resultados demuestran que el analizador lexico funciona correctamente, cumpliendo '
    'con todos los requisitos especificados en la rubrica de evaluacion. El programa '
    'reconoce todos los tokens del lenguaje PF2025, elimina correctamente los comentarios '
    'multilinea, genera los tres archivos de salida (.dep, .tab, .tok) con el formato '
    'adecuado, y detecta errores lexicos indicando la linea exacta donde se encuentran. '
    'La sensibilidad a mayusculas y minusculas se verifica con las palabras "inicio" y "fin" '
    'en minusculas (reconocidas como palabras reservadas) frente a otras variantes que serian '
    'tratadas como identificadores.'
))

# ════════════════════════════════════════════════════════════════
# 9. CONCLUSIONES
# ════════════════════════════════════════════════════════════════
story.append(heading('9. Conclusiones', 0))
story.append(Spacer(1, 6))

story.append(para(
    'A traves del desarrollo de esta practica, se logro comprender de manera profunda el '
    'funcionamiento del analisis lexico como primera fase del proceso de compilacion. Se '
    'comprobolo que los conceptos teoricos de expresiones regulares y automatas finitos '
    'deterministas tienen una aplicacion directa y practica en el diseno de compiladores, '
    'ya que cada expresion regular definida para los tokens del lenguaje se puede traducir '
    'directamente en un automata que reconoce los lexemas correspondientes. La implementacion '
    'en Python demostro que es posible construir un analizador lexico funcional sin necesidad '
    'de herramientas generadoras de analizadores como Lex o Flex, utilizando unicamente la '
    'logica condicional y las estructuras de datos basicas del lenguaje.'
))
story.append(para(
    'Uno de los aspectos mas relevantes de la practica fue el manejo de errores lexicos. Se '
    'implemento un sistema de deteccion que no solo identifica los simbolos no reconocidos, '
    'sino que tambien registra la linea exacta del programa donde ocurre cada error. Esta '
    'informacion es fundamental para que el programador pueda localizar y corregir sus errores '
    'de manera eficiente. El analisis del simbolo @ en el programa de ejemplo demostro que el '
    'sistema funciona correctamente, ya que se detecto el error en la linea correspondiente '
    'y se genero un mensaje descriptivo que permite al usuario identificar y solucionar el '
    'problema rapidamente.'
))
story.append(para(
    'La distincion entre mayusculas y minusculas en el lenguaje PF2025 represento un reto '
    'interesante, ya que obligo a ser preciso en la definicion de las palabras reservadas y en '
    'el proceso de comparacion de lexemas. Esto demuestra la importancia de la especificacion '
    'formal del lenguaje antes de comenzar la implementacion. Ademas, la generacion de la '
    'tabla de simbolos como estructura independiente a la lista de tokens permitio comprender '
    'como se gestiona la informacion de los simbolos en un compilador real, donde la tabla de '
    'simbolos es consultada repetidamente por las fases posteriores del proceso de compilacion.'
))
story.append(para(
    'Personalmente, considero que esta practica fue de gran valor educativo porque conecto '
    'la teoria vista en clase con una implementacion real y funcional. Comprender como un '
    'programa simple puede transformar texto en una secuencia estructurada de tokens me da una '
    'perspectiva mas clara de como funcionan los compiladores profesionales. El trabajo con el '
    'lenguaje PF2025, aunque sencillo en comparacion con lenguajes como C o Java, contiene los '
    'elementos esenciales que permiten entender los principios fundamentales del analisis lexico, '
    'y servira como base solida para la siguiente fase de la practica: el analisis sintactico.'
))

# ════════════════════════════════════════════════════════════════
# 10. REFERENCIAS BIBLIOGRAFICAS
# ════════════════════════════════════════════════════════════════
story.append(heading('10. Referencias Bibliograficas', 0))
story.append(Spacer(1, 6))

refs = [
    'Aho, A. V., Lam, M. S., Sethi, R., &amp; Ullman, J. D. (2006). <i>Compiladores: Principios, '
    'tecnicas y herramientas</i> (2a ed.). Pearson Education.',

    'Appel, A. W. (2004). <i>Modern Compiler Implementation in Java</i> (2a ed.). Cambridge '
    'University Press.',

    'Dragon Book - Aho, Lam, Sethi, Ullman. (2008). Teoria de Automatas y Lenguajes Formales. '
    'Capitulos 1-4.',

    'Guzman S., M. A. (2026). Practica Unidad 4: Analisis Lexico y Sintactico. Instituto '
    'Tecnologico de Cd Guzman. Material de clase.',

    'Louden, K. C. (1997). <i>Compiler Construction: Principles and Practice</i>. PWS '
    'Publishing Company.',

    'Sebesta, R. W. (2012). <i>Conceptos de Lenguajes de Programacion</i> (10a ed.). Pearson '
    'Education.',

    'Python Software Foundation. (2024). Python 3 Documentation: Regular Expressions. '
    'https://docs.python.org/3/library/re.html',
]

for i, ref in enumerate(refs, 1):
    story.append(Paragraph('[%d] %s' % (i, ref), ParagraphStyle(
        name='Ref%d' % i, fontName='Times New Roman', fontSize=10,
        leading=15, alignment=TA_JUSTIFY, textColor=TEXT_PRIMARY,
        leftIndent=36, firstLineIndent=-36, spaceBefore=2, spaceAfter=4
    )))


# ════════════════════════════════════════════════════════════════
# BUILD
# ════════════════════════════════════════════════════════════════
doc.multiBuild(story)
print(f"[OK] PDF generado exitosamente: {output_path}")
