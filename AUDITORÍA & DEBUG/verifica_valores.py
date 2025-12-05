import pandas as pd
import numpy as np
import re
import os
from sqlalchemy import create_engine

# Rutas relativas y configuraciones
BASE_FOLDER = os.path.dirname(os.path.abspath(__file__))
excel_path = os.path.join(BASE_FOLDER, '../SEGUIMIENTO TEMPERAS Y VINILOS Actividad.xlsm')
sheet_name = 'Base De Datos'
header_row = 8

DB_USER = 'postgres'
DB_PASS = 'postgres'
DB_HOST = 'localhost'
DB_PORT = '5432'
DB_NAME = 'temperasvinilos'
engine = create_engine(f'postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}')

df = pd.read_excel(excel_path, sheet_name=sheet_name, header=header_row)
df.columns = [re.sub(r'\s+', ' ', str(c).replace('\n', ' ')).strip() for c in df.columns]
df = df[df['Fecha'].notnull() & df['Maquina'].notnull() & df['Operario'].notnull()]

def print_faltantes(cat_col, dict_actual, msg, limit=20):
    valores = df[cat_col].dropna().unique()
    faltantes = [v for v in valores if v not in dict_actual]
    print(f"\nFALTANTES en {msg}: {len(faltantes)} encontrados")
    print(faltantes[:limit])
    return faltantes

maquinas = pd.read_sql('SELECT nombre_maquina, id_maquina FROM Maquina', engine).set_index('nombre_maquina')['id_maquina'].to_dict()
turnos = pd.read_sql('SELECT descripcion_turno, id_turno FROM Turno', engine).set_index('descripcion_turno')['id_turno'].to_dict()
referencias = pd.read_sql('SELECT nombre_referencia, id_referencia FROM ReferenciaProducto', engine).set_index('nombre_referencia')['id_referencia'].to_dict()
personas = pd.read_sql('SELECT nombre_personal, id_personal FROM Personal', engine).set_index('nombre_personal')['id_personal'].to_dict()
# Subcódigos
subcodigos = pd.read_sql('SELECT descripcion, id_subcodigo_paro FROM SubCodigoParo', engine).set_index('descripcion')['id_subcodigo_paro'].to_dict() if 'SubCodigoParo' in pd.read_sql('SELECT tablename FROM pg_tables', engine)['tablename'].values else {}

f_operario = print_faltantes('Operario', personas, 'Personal')
f_referencia = print_faltantes('Referencia', referencias, 'ReferenciaProducto')
f_turno = print_faltantes('Turno', turnos, 'Turno')

# Subcódigos (busca todas las columnas relevantes)
sub_cols = [col for col in df.columns if 'Sub Codigo de paro' in col]
subc_faltantes = set()
for col in sub_cols:
    subc_faltantes.update([x for x in df[col].dropna().unique() if x not in subcodigos])
print(f"\nFALTANTES en SubCodigoParo: {len(subc_faltantes)} encontrados")
print(list(subc_faltantes)[:20])

# SQL de inserción sugerido
print('\nSQL para agregar OPERARIOS:')
for v in f_operario:
    print(f"INSERT INTO Personal (nombre_personal) VALUES ('{v}');")

print('\nSQL para agregar REFERENCIAS:')
for v in f_referencia:
    print(f"INSERT INTO ReferenciaProducto (nombre_referencia) VALUES ('{v}');")

print('\nSQL para agregar TURNOS:')
for v in f_turno:
    print(f"INSERT INTO Turno (descripcion_turno) VALUES ('{v}');")

print('\nSQL para agregar SUBCODIGOS:')
for v in subc_faltantes:
    print(f"INSERT INTO SubCodigoParo (descripcion) VALUES ('{v}');")
