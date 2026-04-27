#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
==============================================================================
 ANALIZADOR LEXICO - LENGUAJE PF2025
==============================================================================
 Instituto Tecnologico de Cd Guzman
 Departamento de Sistemas y Computacion
 Materia: Lenguajes y Automatas 1
 Profesor: Marco Antonio Guzman S.

 Descripcion:
 Este programa implementa un analizador lexico para el lenguaje de
 programacion PF2025. Lee un archivo fuente (progfte.txt), elimina
 comentarios y espacios innecesarios, genera el codigo depurado
 (progfte.dep), la tabla de simbolos (progfte.tab) y la lista de
 tokens (progfte.tok).

 Tokens reconocidos:
   - Palabras reservadas: pf2025, decl, inicio, fin, end, Ent, cad,
     Bool, leerdig, leercad, impdig, impcad, impBool, if, then, do, while
   - Operadores: +, -, *, /, :=, =, (, ), ;, ,
   - Identificadores: letra(letra|digito)*
   - Constantes enteras: digito+
   - Cadenas literales: "..."
   - Comentarios: /* ... */ (se eliminan, no generan token)

==============================================================================
"""

import re
import os

# ===========================================================================
# DEFINICION DE TOKENS Y TABLA DE SIMBOLOS
# ===========================================================================

# Diccionario de palabras reservadas y sus tokens asociados
PALABRAS_RESERVADAS = {
    'pf2025':   ('PROG',    100),
    'decl':     ('DECL',    101),
    'inicio':   ('INICIO',  102),
    'fin':      ('FIN',     103),
    'end':      ('END',     104),
    'if':       ('IF',      105),
    'then':     ('THEN',    106),
    'do':       ('DO',      107),
    'while':    ('WHILE',   108),
    'Ent':      ('TIPO',    200),
    'cad':      ('TIPO',    200),
    'Bool':     ('TIPO',    200),
    'booleano': ('TIPO',    200),
    'leerdig':  ('LEERDIG', 300),
    'leercad':  ('LEERCAD', 301),
    'impdig':   ('IMPDIG',  302),
    'impcad':   ('IMPCAD',  303),
    'impBool':  ('IMPBOOL', 304),
    'true':     ('CTE_BOOL', 400),
    'false':    ('CTE_BOOL', 401),
}

# Diccionario de operadores y simbolos especiales (un caracter)
OPERADORES = {
    ';':  ('PC',     500),
    ':=': ('ASIG',   501),
    '+':  ('MAS',    502),
    '-':  ('MENOS',  503),
    '/':  ('DIV',    504),
    '*':  ('MUL',    505),
    '(':  ('PAREN',  506),
    ')':  ('TESIS',  507),
    '=':  ('IGUAL',  508),
    ',':  ('COMA',   509),
}

# Conjunto de operadores de un solo caracter (para busqueda rapida)
OPERADORES_1CHAR = set(k for k in OPERADORES if len(k) == 1)

# Contador para identificadores (comienza en 600)
id_counter = 600

# Contador para constantes enteras (comienza en 700)
cte_counter = 700

# Contador para cadenas literales (comienza en 800)
cad_counter = 800


class AnalizadorLexico:
    """
    Clase principal del analizador lexico para el lenguaje PF2025.
    Realiza el analisis lexico completo del programa fuente y genera
    los archivos de salida: .dep, .tab y .tok
    """

    def __init__(self, archivo_entrada):
        """
        Constructor: inicializa el analizador con el archivo fuente.
        Args:
            archivo_entrada (str): Ruta del archivo progfte.txt
        """
        self.archivo_entrada = archivo_entrada
        self.lineas_originales = []     # Lineas del archivo original
        self.codigo_depurado = []       # Lineas sin comentarios ni espacios extra
        self.tabla_simbolos = []        # Lista de simbolos reconocidos
        self.lista_tokens = []          # Lista de tokens con referencia de linea
        self.errores = []               # Lista de errores lexicos encontrados
        self.lexemas_set = set()        # Conjunto para evitar duplicados en tabla
        # FIX #1: Mapa lexema -> ref para busqueda O(1) en vez de recorrer toda la tabla
        self.lexema_a_ref = {}          # Diccionario de referencia rapida por lexema

    # =========================================================================
    # METODO 1: Lectura del archivo fuente
    # =========================================================================
    def leer_archivo(self):
        """
        Lee el archivo fuente y almacena cada linea con su numero de renglon.
        Maneja errores de lectura de archivo.
        """
        try:
            with open(self.archivo_entrada, 'r', encoding='utf-8') as f:
                self.lineas_originales = f.readlines()
            print(f"[OK] Archivo leido: {self.archivo_entrada}")
            print(f"[OK] Total de lineas: {len(self.lineas_originales)}")
        except FileNotFoundError:
            print(f"[ERROR] No se encontro el archivo: {self.archivo_entrada}")
            exit(1)
        except Exception as e:
            print(f"[ERROR] Error al leer el archivo: {e}")
            exit(1)

    # =========================================================================
    # METODO 2: Depuracion del codigo (eliminacion de comentarios y limpieza)
    # =========================================================================
    def _limpiar_linea_fuera_cadenas(self, linea):
        """
        Limpia espacios/tabuladores en una linea respetando el contenido
        dentro de cadenas literales entre comillas dobles.
        FIX #2 y #5: Antes se aplicaba re.sub a toda la linea incluyendo cadenas,
        lo cual destruia el contenido de las cadenas literales.
        """
        resultado = []
        dentro_cadena = False
        for ch in linea:
            if ch == '"' and not dentro_cadena:
                dentro_cadena = True
                resultado.append(ch)
            elif ch == '"' and dentro_cadena:
                dentro_cadena = False
                resultado.append(ch)
            elif dentro_cadena:
                # Dentro de cadena: preservar todo tal cual
                resultado.append(ch)
            else:
                # Fuera de cadena: reemplazar tab por espacio
                if ch == '\t':
                    resultado.append(' ')
                else:
                    resultado.append(ch)

        nueva_linea = ''.join(resultado)

        # Reducir multiples espacios a uno solo, pero solo fuera de cadenas
        # Usamos un metodo seguro que respeta las comillas
        partes = []
        dentro = False
        buffer = ""
        for ch in nueva_linea:
            if ch == '"':
                if dentro:
                    buffer += ch
                    partes.append(buffer)
                    buffer = ""
                    dentro = False
                else:
                    if buffer:
                        # Limpiar espacios multiples en la parte fuera de cadena
                        buffer = re.sub(r' +', ' ', buffer)
                        partes.append(buffer)
                        buffer = ""
                    buffer = ch
                    dentro = True
            elif dentro:
                buffer += ch
            else:
                buffer += ch

        if buffer:
            buffer = re.sub(r' +', ' ', buffer)
            partes.append(buffer)

        nueva_linea = ''.join(partes)
        return nueva_linea

    def depurar_codigo(self):
        """
        Elimina comentarios del tipo /* ... */ y limpia espacios innecesarios
        (tabuladores, multiples espacios). Genera el codigo depurado que
        se guardara en progfte.dep.
        El analizador soporta comentarios multinea.
        FIX #2/#5: La limpieza de espacios ahora respeta el contenido de
        las cadenas literales para no alterarlas.
        """
        dentro_comentario = False
        codigo_depurado_lineas = []

        for i, linea in enumerate(self.lineas_originales, 1):
            nueva_linea = ""
            j = 0
            while j < len(linea):
                # Detectar inicio de comentario /*
                if not dentro_comentario and j + 1 < len(linea) and linea[j] == '/' and linea[j + 1] == '*':
                    dentro_comentario = True
                    j += 2  # Saltar los caracteres /*
                    continue
                # Detectar fin de comentario */
                if dentro_comentario and j + 1 < len(linea) and linea[j] == '*' and linea[j + 1] == '/':
                    dentro_comentario = False
                    j += 2  # Saltar los caracteres */
                    continue
                # Si estamos dentro de un comentario, omitir el caracter
                if dentro_comentario:
                    j += 1
                    continue
                # Caracter normal: agregarlo
                nueva_linea += linea[j]
                j += 1

            # Limpiar la linea respetando cadenas literales
            nueva_linea = self._limpiar_linea_fuera_cadenas(nueva_linea)

            # Eliminar espacios al inicio y final de la linea (fuera de cadenas)
            nueva_linea = nueva_linea.strip()
            # Eliminar espacios antes de punto y coma
            nueva_linea = re.sub(r' +;', ';', nueva_linea)
            # Eliminar espacios antes de coma
            nueva_linea = re.sub(r' +,', ',', nueva_linea)
            # Eliminar espacios antes de parentesis de cierre
            nueva_linea = re.sub(r' +\)', ')', nueva_linea)
            # Eliminar espacios despues de parentesis de apertura
            nueva_linea = re.sub(r'\( +', '(', nueva_linea)

            codigo_depurado_lineas.append(nueva_linea)

        self.codigo_depurado = codigo_depurado_lineas
        print(f"[OK] Codigo depurado generado ({len(self.codigo_depurado)} lineas)")

    # =========================================================================
    # METODO 3: Generacion del archivo depurado (.dep)
    # =========================================================================
    def generar_dep(self, ruta_salida):
        """
        Escribe el codigo depurado al archivo progfte.dep.
        Solo incluye lineas que no esten completamente vacias.
        Args:
            ruta_salida (str): Ruta del archivo .dep
        """
        with open(ruta_salida, 'w', encoding='utf-8') as f:
            for linea in self.codigo_depurado:
                if linea.strip():  # Solo escribir lineas no vacias
                    f.write(linea + '\n')
        print(f"[OK] Archivo depurado generado: {ruta_salida}")

    # =========================================================================
    # METODO AUXILIAR: Registrar simbolo en tabla
    # =========================================================================
    def _registrar_simbolo(self, lexema, token, ref):
        """
        Registra un simbolo en la tabla si no existe.
        FIX #1: Actualiza tambien el mapa lexema_a_ref para busqueda O(1).
        """
        if lexema not in self.lexemas_set:
            self.tabla_simbolos.append({
                'no': len(self.tabla_simbolos) + 1,
                'lexema': lexema,
                'token': token,
                'ref': ref
            })
            self.lexemas_set.add(lexema)
            self.lexema_a_ref[lexema] = ref

    def _obtener_ref(self, lexema):
        """Obtiene la referencia de un lexema ya registrado. O(1) con el mapa."""
        return self.lexema_a_ref.get(lexema, None)

    # =========================================================================
    # METODO 4: Analisis lexico principal
    # =========================================================================
    def analizar(self):
        """
        Realiza el analisis lexico completo del codigo depurado.
        Para cada linea, identifica tokens, palabras reservadas,
        identificadores, constantes, cadenas, operadores y errores.
        Almacena resultados en tabla_simbolos, lista_tokens y errores.
        """
        global id_counter, cte_counter, cad_counter

        id_counter = 600
        cte_counter = 700
        cad_counter = 800

        for num_linea, linea in enumerate(self.codigo_depurado, 1):
            if not linea.strip():
                continue  # Saltar lineas vacias

            pos = 0
            n = len(linea)

            while pos < n:
                # --- Ignorar espacios ---
                if linea[pos].isspace():
                    pos += 1
                    continue

                # --- Detectar cadenas literales entre comillas ---
                if linea[pos] == '"':
                    pos += 1
                    lexema_cadena = ""
                    while pos < n and linea[pos] != '"':
                        lexema_cadena += linea[pos]
                        pos += 1
                    if pos < n and linea[pos] == '"':
                        pos += 1  # Consumir la comilla de cierre
                    else:
                        # Error: cadena sin comilla de cierre
                        self.errores.append({
                            'linea': num_linea,
                            'lexema': lexema_cadena,
                            'descripcion': f'Cadena sin comilla de cierre: "{lexema_cadena}'
                        })
                        continue

                    lexema_completo = '"' + lexema_cadena + '"'
                    # FIX #1: Obtener referencia correcta de la cadena
                    ref_existente = self._obtener_ref(lexema_completo)
                    if ref_existente is None:
                        ref_existente = cad_counter
                        self._registrar_simbolo(lexema_completo, 'CAD_LIT', ref_existente)
                        cad_counter += 1
                    self.lista_tokens.append({
                        'renglon': num_linea,
                        'lexema': lexema_completo,
                        'token': 'CAD_LIT',
                        'token_num': ref_existente,  # FIX: ref correcta, no cad_counter-1
                        'descripcion': 'Cadena literal'
                    })
                    continue

                # --- Detectar operadores de dos caracteres (:=) ---
                # FIX #4: Verificar que haya un caracter despues de ':'
                if linea[pos] == ':' and pos + 1 < n and linea[pos + 1] == '=':
                    token_info = OPERADORES[':=']
                    self._registrar_simbolo(':=', token_info[0], token_info[1])
                    self.lista_tokens.append({
                        'renglon': num_linea,
                        'lexema': ':=',
                        'token': token_info[0],
                        'token_num': token_info[1],
                        'descripcion': 'Asignacion'
                    })
                    pos += 2
                    continue

                # --- Detectar operadores de un caracter ---
                if linea[pos] in OPERADORES_1CHAR:
                    lexema_op = linea[pos]
                    token_info = OPERADORES[lexema_op]
                    self._registrar_simbolo(lexema_op, token_info[0], token_info[1])
                    self.lista_tokens.append({
                        'renglon': num_linea,
                        'lexema': lexema_op,
                        'token': token_info[0],
                        'token_num': token_info[1],
                        'descripcion': f'Operador {lexema_op}'
                    })
                    pos += 1
                    continue

                # --- Detectar numeros enteros (constantes) ---
                if linea[pos].isdigit():
                    inicio_num = pos
                    while pos < n and linea[pos].isdigit():
                        pos += 1
                    lexema_num = linea[inicio_num:pos]
                    # FIX #1: Obtener referencia correcta usando mapa O(1)
                    ref_existente = self._obtener_ref(lexema_num)
                    if ref_existente is None:
                        ref_existente = cte_counter
                        self._registrar_simbolo(lexema_num, 'CENT', ref_existente)
                        cte_counter += 1
                    self.lista_tokens.append({
                        'renglon': num_linea,
                        'lexema': lexema_num,
                        'token': 'CENT',
                        'token_num': ref_existente,
                        'descripcion': 'Constante entera'
                    })
                    continue

                # --- Detectar identificadores y palabras reservadas ---
                # FIX #3: Los identificadores SOLO pueden iniciar con letra (a-z, A-Z)
                # El guion bajo '_' NO es valido como primer caracter segun la ER del
                # lenguaje PF2025: id = letra(letra|digito)*
                if linea[pos].isalpha():
                    inicio_id = pos
                    while pos < n and (linea[pos].isalnum() or linea[pos] == '_'):
                        pos += 1
                    lexema_id = linea[inicio_id:pos]

                    # Verificar si es palabra reservada
                    if lexema_id in PALABRAS_RESERVADAS:
                        token_info = PALABRAS_RESERVADAS[lexema_id]
                        self._registrar_simbolo(lexema_id, token_info[0], token_info[1])
                        self.lista_tokens.append({
                            'renglon': num_linea,
                            'lexema': lexema_id,
                            'token': token_info[0],
                            'token_num': token_info[1],
                            'descripcion': f'Palabra reservada ({token_info[0]})'
                        })
                    else:
                        # Identificador valido (ya verificamos que inicia con letra)
                        ref_existente = self._obtener_ref(lexema_id)
                        if ref_existente is None:
                            ref_existente = id_counter
                            self._registrar_simbolo(lexema_id, 'id', ref_existente)
                            id_counter += 1
                        self.lista_tokens.append({
                            'renglon': num_linea,
                            'lexema': lexema_id,
                            'token': 'id',
                            'token_num': ref_existente,
                            'descripcion': 'Identificador'
                        })
                    continue

                # --- Identificador invalido (inicia con guion bajo) ---
                # FIX #3 mejorado: Si el caracter es _ seguido de alfanumericos,
                # consumir el lexema completo y reportarlo como un solo error
                if linea[pos] == '_' and pos + 1 < n and (linea[pos + 1].isalnum() or linea[pos + 1] == '_'):
                    inicio_id = pos
                    while pos < n and (linea[pos].isalnum() or linea[pos] == '_'):
                        pos += 1
                    lexema_id = linea[inicio_id:pos]
                    self.errores.append({
                        'linea': num_linea,
                        'lexema': lexema_id,
                        'descripcion': f'Token identificador no valido: {lexema_id} (los identificadores deben iniciar con letra)'
                    })
                    continue

                # --- Caracter no identificado (error lexico) ---
                self.errores.append({
                    'linea': num_linea,
                    'lexema': linea[pos],
                    'descripcion': f'Simbolo no identificado: {linea[pos]} (posible error)'
                })
                pos += 1

        print(f"[OK] Analisis lexico completado")
        print(f"[OK] Tokens encontrados: {len(self.lista_tokens)}")
        print(f"[OK] Simbolos en tabla: {len(self.tabla_simbolos)}")
        print(f"[OK] Errores lexicos: {len(self.errores)}")

    # =========================================================================
    # METODO 5: Generacion de la tabla de simbolos (.tab)
    # =========================================================================
    def generar_tab(self, ruta_salida):
        """
        Genera el archivo de tabla de simbolos progfte.tab.
        Formato: No | LEXEMA | TOKEN | REF
        Args:
            ruta_salida (str): Ruta del archivo .tab
        """
        with open(ruta_salida, 'w', encoding='utf-8') as f:
            f.write("=" * 60 + "\n")
            f.write("        TABLA DE SIMBOLOS - ANALIZADOR LEXICO PF2025\n")
            f.write("=" * 60 + "\n")
            f.write(f"{'No':<6} {'LEXEMA':<25} {'TOKEN':<15} {'REF':<6}\n")
            f.write("-" * 60 + "\n")
            for sim in self.tabla_simbolos:
                f.write(f"{sim['no']:<6} {sim['lexema']:<25} {sim['token']:<15} {sim['ref']:<6}\n")
            f.write("=" * 60 + "\n")
            f.write(f"Total de simbolos: {len(self.tabla_simbolos)}\n")
        print(f"[OK] Tabla de simbolos generada: {ruta_salida}")

    # =========================================================================
    # METODO 6: Generacion de la lista de tokens (.tok)
    # =========================================================================
    def generar_tok(self, ruta_salida):
        """
        Genera el archivo de lista de tokens progfte.tok.
        Incluye todos los tokens encontrados con su renglon de referencia,
        asi como los errores lexicos detectados.
        Args:
            ruta_salida (str): Ruta del archivo .tok
        """
        with open(ruta_salida, 'w', encoding='utf-8') as f:
            f.write("=" * 70 + "\n")
            f.write("     LISTA DE LEXEMAS Y TOKENS - ANALIZADOR LEXICO PF2025\n")
            f.write("=" * 70 + "\n\n")

            f.write("--- TOKENS RECONOCIDOS ---\n")
            f.write("-" * 70 + "\n")
            for tok in self.lista_tokens:
                f.write(f"Renglon: {tok['renglon']}, Lexema: {tok['lexema']}, "
                        f"Token: {tok['token_num']} {tok['token']}\n")

            f.write("\n" + "=" * 70 + "\n")
            f.write("--- ERRORES LEXICOS ---\n")
            f.write("-" * 70 + "\n")
            if self.errores:
                for err in self.errores:
                    f.write(f"Renglon: {err['linea']}, {err['descripcion']}\n")
            else:
                f.write("No se encontraron errores lexicos.\n")

            f.write("\n" + "=" * 70 + "\n")
            f.write(f"Total de tokens: {len(self.lista_tokens)}\n")
            f.write(f"Total de errores: {len(self.errores)}\n")
        print(f"[OK] Lista de tokens generada: {ruta_salida}")

    # =========================================================================
    # METODO 7: Mostrar resultados en consola
    # =========================================================================
    def mostrar_resultados(self):
        """
        Muestra en consola los resultados del analisis lexico:
        tabla de simbolos, lista de tokens y errores encontrados.
        """
        print("\n" + "=" * 60)
        print("           TABLA DE SIMBOLOS")
        print("=" * 60)
        print(f"{'No':<6} {'LEXEMA':<25} {'TOKEN':<15} {'REF':<6}")
        print("-" * 60)
        for sim in self.tabla_simbolos:
            print(f"{sim['no']:<6} {sim['lexema']:<25} {sim['token']:<15} {sim['ref']:<6}")
        print("=" * 60)

        print("\n" + "=" * 70)
        print("           LISTA DE TOKENS")
        print("=" * 70)
        for tok in self.lista_tokens:
            print(f"Renglon: {tok['renglon']}, Lexema: {tok['lexema']}, "
                  f"Token: {tok['token_num']} {tok['token']}")
        print("=" * 70)

        if self.errores:
            print("\n" + "=" * 70)
            print("           ERRORES LEXICOS")
            print("=" * 70)
            for err in self.errores:
                print(f"Renglon: {err['linea']}, {err['descripcion']}")
            print("=" * 70)
        else:
            print("\n[INFO] No se encontraron errores lexicos.")


# ===========================================================================
# FUNCION PRINCIPAL
# ===========================================================================
def main():
    """
    Funcion principal que ejecuta todo el proceso del analizador lexico:
    1. Lee el archivo fuente (progfte.txt)
    2. Depura el codigo (elimina comentarios, espacios)
    3. Genera progfte.dep
    4. Realiza el analisis lexico
    5. Genera progfte.tab y progfte.tok
    """
    print("=" * 70)
    print("    ANALIZADOR LEXICO - LENGUAJE DE PROGRAMACION PF2025")
    print("    Instituto Tecnologico de Cd Guzman")
    print("=" * 70)
    print()

    # Definir rutas de archivos (relativas a la raiz del proyecto)
    directorio_src = os.path.dirname(os.path.abspath(__file__))
    directorio_proyecto = os.path.dirname(directorio_src)
    carpeta_entrada = os.path.join(directorio_proyecto, 'entrada')
    carpeta_salida = os.path.join(directorio_proyecto, 'salida')

    archivo_entrada = os.path.join(carpeta_entrada, 'progfte.txt')
    archivo_dep = os.path.join(carpeta_salida, 'progfte.dep')
    archivo_tab = os.path.join(carpeta_salida, 'progfte.tab')
    archivo_tok = os.path.join(carpeta_salida, 'progfte.tok')

    # Crear instancia del analizador lexico
    analizador = AnalizadorLexico(archivo_entrada)

    # Paso 1: Leer archivo fuente
    print("\n--- PASO 1: Lectura del archivo fuente ---")
    analizador.leer_archivo()

    # Paso 2: Depurar codigo (eliminar comentarios y limpiar)
    print("\n--- PASO 2: Depuracion del codigo ---")
    analizador.depurar_codigo()

    # Paso 3: Generar archivo depurado
    print("\n--- PASO 3: Generacion de archivo .dep ---")
    analizador.generar_dep(archivo_dep)

    # Paso 4: Analisis lexico
    print("\n--- PASO 4: Analisis lexico ---")
    analizador.analizar()

    # Paso 5: Generar tabla de simbolos
    print("\n--- PASO 5: Generacion de tabla de simbolos .tab ---")
    analizador.generar_tab(archivo_tab)

    # Paso 6: Generar lista de tokens
    print("\n--- PASO 6: Generacion de lista de tokens .tok ---")
    analizador.generar_tok(archivo_tok)

    # Mostrar resultados
    print("\n--- RESULTADOS ---")
    analizador.mostrar_resultados()

    print("\n" + "=" * 70)
    print("    PROCESO COMPLETADO EXITOSAMENTE")
    print(f"    Archivos generados en: {carpeta_salida}")
    print("=" * 70)


if __name__ == "__main__":
    main()
