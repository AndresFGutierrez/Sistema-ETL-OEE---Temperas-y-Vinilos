import pandas as pd
import numpy as np
import re
import os
from sqlalchemy import create_engine

# ================================================================================
# ETL PRODUCCION - TEMPERAS Y VINILOS (VERSIÓN FINAL - LIMPIEZA COMPLETA)
# Carga datos desde Excel a PostgreSQL (produccion y detalleparo)
# ================================================================================

# --- Configuración de Conexión ---
BASE_FOLDER = os.path.dirname(os.path.abspath(__file__))
excel_path = os.path.join(BASE_FOLDER, '../SEGUIMIENTO TEMPERAS Y VINILOS Actividad.xlsm')
sheet_name = 'Base De Datos'
header_row = 8

# Conexión a PostgreSQL
engine = create_engine(f'postgresql+psycopg2://postgres:postgres@localhost:5432/temperasvinilos')

print("\n" + "="*80)
print("INICIANDO ETL PRODUCCION - TEMPERAS Y VINILOS (FINAL)")
print("="*80 + "\n")

# --- PASO 1: Lectura y Limpieza Base ---
print("[1] Leyendo datos desde Excel...")
df = pd.read_excel(excel_path, sheet_name=sheet_name, header=header_row)
df.columns = [re.sub(r'\s+', ' ', str(c).replace('\n', ' ')).strip() for c in df.columns]

print(f"    Total filas en Excel: {len(df)}")

# Filtro: filas con Fecha, Máquina y Operario válidos
df = df[df['Fecha'].notnull() & df['Maquina'].notnull() & df['Operario'].notnull()]
print(f"    Filas después de filtro: {len(df)}\n")

# --- PASO 2: Normalización de Campos ---
print("[2] Normalizando campos maestra...")
map_text = lambda s: str(s).strip().upper() if pd.notnull(s) else None
for col in ['Operario', 'Referencia', 'Turno', 'Maquina']:
    if col in df.columns:
        df[col] = df[col].apply(map_text)

# --- PASO 3: Carga de Catálogos (FK Lookup) ---
print("[3] Cargando catálogos de la BD...")
personas = pd.read_sql('SELECT UPPER(TRIM(nombre_personal)) AS k, id_personal FROM personal', engine).set_index('k')['id_personal'].to_dict()
referencias = pd.read_sql('SELECT UPPER(TRIM(nombre_referencia)) AS k, id_referencia FROM referenciaproducto', engine).set_index('k')['id_referencia'].to_dict()
turnos = pd.read_sql('SELECT UPPER(TRIM(descripcion_turno)) AS k, id_turno FROM turno', engine).set_index('k')['id_turno'].to_dict()
maquinas = pd.read_sql('SELECT UPPER(TRIM(nombre_maquina)) AS k, id_maquina FROM maquina', engine).set_index('k')['id_maquina'].to_dict()

# --- PASO 4: Preparación de DataFrame para Produccion ---
print("[4] Preparando DataFrame para Produccion...")
prod_cols = [
    'Fecha','Mes','Año','Maquina','Operario','Referencia','Unidades producidas cada minuto','Unidad por display',
    'Display por paca','Pacas producidas','Horas trabajadas','Turno','Horas no trabajadas','Tipo de paro',
    'Observaciones de paro','Tiempo de Paro','Observaciones'
]

# Detectar columnas de paros
codigo_cols = [c for c in df.columns if re.match(r'(?i)^Codigo de paro \d+$', c.strip())]
codigo_horas_cols = [c for c in df.columns if re.match(r'(?i)^Codigo \d+ en horas$', c.strip())]
subcodigo_cols = [c for c in df.columns if re.match(r'(?i)^Sub Codigo de paro \d+$', c.strip()) or re.match(r'(?i)^Subcodigo \d+$', c.strip())]
otros_cols = [c for c in df.columns if 'Área involucrada' in c or 'Personal involucrado' in c]

all_needed_cols = prod_cols + codigo_cols + codigo_horas_cols + subcodigo_cols + otros_cols
all_needed_cols = list(dict.fromkeys(all_needed_cols))
df_prod = df[all_needed_cols].copy()

# --- PASO 5: Mapeo de Foreign Keys ---
print("[5] Mapeando Foreign Keys...")
for fkname, fkdict in [('id_maquina', maquinas), ('id_turno', turnos), ('id_referencia', referencias), ('id_operario', personas)]:
    base = fkname.split('_',1)[1].capitalize()
    if base in df_prod.columns:
        df_prod[fkname] = df_prod[base].map(fkdict)

# Validar FK críticas
fk_crits = ['id_maquina', 'id_operario', 'id_turno', 'id_referencia']
df_prod_valid = df_prod.dropna(subset=fk_crits).copy()
print(f"    Filas con FK completos: {len(df_prod_valid)}\n")

# --- PASO 6: Rename Columnas y Preparar Insert Produccion ---
print("[6] Preparando datos para inserción en produccion...")
rename_dict = {
    'Fecha': 'fecha', 'Mes': 'mes', 'Año': 'anio',
    'Unidades producidas cada minuto': 'unidades_producidas_min',
    'Unidad por display': 'unidad_por_display', 'Display por paca': 'display_por_paca',
    'Pacas producidas': 'pacas_producidas', 'Horas trabajadas': 'horas_trabajadas',
    'Horas no trabajadas': 'horas_no_trabajadas', 'Tipo de paro': 'tipo_paro',
    'Observaciones de paro': 'observaciones_paro', 'Tiempo de Paro':'tiempo_paro',
    'Observaciones': 'observaciones_generales'
}
df_prod_valid = df_prod_valid.rename(columns=rename_dict)

columnas_insert = [
    'fecha','mes','anio','id_maquina','id_operario','id_referencia',
    'unidades_producidas_min','unidad_por_display','display_por_paca','pacas_producidas',
    'horas_trabajadas','id_turno','horas_no_trabajadas','tipo_paro',
    'observaciones_paro','tiempo_paro','observaciones_generales'
]

for col in columnas_insert:
    if col not in df_prod_valid.columns:
        df_prod_valid[col] = None

# Seleccionar solo columnas a insertar
df_to_insert = df_prod_valid[columnas_insert].copy()

# 🔧 LIMPIEZA CRÍTICA: Reemplazar "No aplica" y valores inválidos con NULL
print("    Limpiando valores inválidos...")
invalid_values = ['No aplica', 'No Aplica', 'no aplica', 'N/A', 'n/a', 'NULL', 'null', '']

# Para columnas numéricas
numeric_cols = ['unidades_producidas_min', 'unidad_por_display', 'display_por_paca', 
                'pacas_producidas', 'horas_trabajadas', 'horas_no_trabajadas', 'tiempo_paro']
for col in numeric_cols:
    if col in df_to_insert.columns:
        # Reemplazar valores inválidos
        for invalid in invalid_values:
            df_to_insert[col] = df_to_insert[col].replace(invalid, None)
        # Convertir a numérico
        df_to_insert[col] = pd.to_numeric(df_to_insert[col], errors='coerce')

# Convertir FK columns a int64
fk_columns = ['id_maquina', 'id_operario', 'id_referencia', 'id_turno']
for col in fk_columns:
    if col in df_to_insert.columns:
        df_to_insert[col] = df_to_insert[col].astype(np.int64)

# Convertir fechas a string formato ISO para PostgreSQL
df_to_insert['fecha'] = df_to_insert['fecha'].astype(str)

print(f"    Filas finales a insertar: {len(df_to_insert)}\n")

print("[7] Insertando datos en tabla produccion...")
try:
    df_to_insert.to_sql('produccion', con=engine, if_exists='append', index=False)
    print(f"    ✓ {len(df_to_insert)} registros insertados en produccion\n")
except Exception as ex:
    print(f"    ✗ ERROR en produccion: {ex}\n")
    print(f"    Muestra de datos problemáticos:")
    print(df_to_insert.head(3))
    raise

# --- PASO 8: Preparar y Cargar DetalleParo ---
print("[8] Procesando detalleparo...")

def lower_strip(txt):
    if txt is None:
        return ''
    return str(txt).lower().replace('ó','o').replace('í','i').replace('ú','u').replace('é','e').replace('á','a').strip()

colnames = {lower_strip(col):col for col in df_prod_valid.columns}

def get_possible_col(nro, tipo):
    """Encuentra la columna correcta para código/hora/subcodigo de paro N"""
    if tipo == 'code':
        bases = [f'codigo de paro {nro}', f'código de paro {nro}']
    elif tipo == 'sub':
        bases = [f'sub codigo de paro {nro}', f'subcodigo {nro}']
    elif tipo == 'hora':
        bases = [f'codigo {nro} en horas', f'código {nro} en horas']
    for b in bases:
        bb = lower_strip(b)
        if bb in colnames:
            return colnames[bb]
    return None

# Valores que marcan paros no válidos
skip_vals_cod = ['no aplica','n/a','sin especificar','nan',None]

# Obtener IDs de produccion para mapeo
qres = pd.read_sql(
    f"SELECT id_produccion, fecha FROM produccion ORDER BY id_produccion DESC LIMIT {len(df_prod_valid)}",
    engine
)

if len(qres) == 0:
    print("    ⚠️  ADVERTENCIA: No hay registros en produccion.")
else:
    qres = qres.sort_values(['fecha', 'id_produccion']).reset_index(drop=True)
    
    # Cargar catálogos para DetalleParo
    tiposparo = pd.read_sql('SELECT descripcion, id_tipo_paro FROM tipoparo', engine).set_index('descripcion')['id_tipo_paro'].to_dict()
    subcodigos = pd.read_sql('SELECT descripcion, id_subcodigo_paro FROM subcodigoparo', engine).set_index('descripcion')['id_subcodigo_paro'].to_dict()
    
    # Procesar paros
    detalle_rows = []
    for idx, row in df_prod_valid.iterrows():
        if idx >= len(qres): 
            continue
        id_prod = qres.iloc[idx]['id_produccion']
        
        # Iterar sobre los 18 paros posibles
        for nro in range(1, 19):
            cod_col = get_possible_col(nro, 'code')
            hrs_col = get_possible_col(nro, 'hora')
            sub_col = get_possible_col(nro, 'sub')
            
            cod = row.get(cod_col, None) if cod_col else None
            horas = row.get(hrs_col, None) if hrs_col else None
            subcod = row.get(sub_col, None) if sub_col else None
            
            cod_ok = pd.notnull(cod) and str(cod).strip().lower() not in skip_vals_cod
            
            if cod_ok:
                try:
                    horas_txt = str(horas) if pd.notnull(horas) else ""
                    minutos = (
                        float(re.sub(r'[^0-9.]+', '', horas_txt.replace(',','.')))
                        if re.search(r'[0-9]', horas_txt) else None
                    )
                    if minutos is not None and ('hrs' in horas_txt or 'hr' in horas_txt):
                        minutos = minutos * 60
                except Exception:
                    minutos = None
                
                detalle_rows.append({
                    'id_produccion': int(id_prod),
                    'id_tipo_paro': int(tiposparo.get(str(cod), 1)) if pd.notnull(tiposparo.get(str(cod))) else 1,
                    'id_subcodigo_paro': int(subcodigos.get(str(subcod), 1)) if pd.notnull(subcodigos.get(str(subcod))) else 1,
                    'tiempo_paro_horas': None if minutos is None else round(minutos/60, 2),
                    'tiempo_paro_minutos': minutos,
                    'observacion': row.get('observaciones_paro', None),
                    'id_area': None,
                    'id_personal': None,
                    'causa': None
                })
    
    if len(detalle_rows) > 0:
        df_detparo_BD = pd.DataFrame(detalle_rows)
        try:
            df_detparo_BD.to_sql('detalleparo', con=engine, if_exists='append', index=False)
            print(f"    ✓ {len(df_detparo_BD)} registros insertados en detalleparo")
        except Exception as ex:
            print(f"    ✗ ERROR en detalleparo: {ex}")
    else:
        print("    ℹ No hay paros válidos para insertar en detalleparo")

print("\n" + "="*80)
print("ETL COMPLETADO EXITOSAMENTE")
print("="*80 + "\n")

# --- VERIFICACIÓN FINAL ---
print("[VERIFICACIÓN] Contando registros insertados:")
prod_count = pd.read_sql("SELECT COUNT(*) as cnt FROM produccion", engine)
detalle_count = pd.read_sql("SELECT COUNT(*) as cnt FROM detalleparo", engine)
print(f"    ✓ Produccion: {prod_count['cnt'].values[0]} registros")
print(f"    ✓ DetalleParo: {detalle_count['cnt'].values[0]} registros\n")
