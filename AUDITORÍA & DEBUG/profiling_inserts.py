import pandas as pd
import numpy as np
import re
import os
from sqlalchemy import create_engine

# Configuración general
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

def sql_escape(val):
    return str(val).replace("'", "''") if pd.notnull(val) else None

df = pd.read_excel(excel_path, sheet_name=sheet_name, header=header_row)
df.columns = [re.sub(r'\s+', ' ', str(c).replace('\n', ' ')).strip() for c in df.columns]

# Homogeneizar posibles FK
for col in ['Operario','Referencia','Turno','Maquina']:
    if col in df.columns:
        df[col] = df[col].astype(str).str.strip().str.upper()

personas = pd.read_sql('SELECT UPPER(TRIM(nombre_personal)) AS k, id_personal FROM Personal',engine).set_index('k')['id_personal'].to_dict()
referencias = pd.read_sql('SELECT UPPER(TRIM(nombre_referencia)) AS k, id_referencia FROM ReferenciaProducto',engine).set_index('k')['id_referencia'].to_dict()
turnos = pd.read_sql('SELECT UPPER(TRIM(descripcion_turno)) AS k, id_turno FROM Turno',engine).set_index('k')['id_turno'].to_dict()
maquinas = pd.read_sql('SELECT UPPER(TRIM(nombre_maquina)) AS k, id_maquina FROM Maquina',engine).set_index('k')['id_maquina'].to_dict()

# Perfila y resumen de nulls
print('--- Resumen de datos vacíos / nulos (profiling por columna) ---')
profile = []
for col in df.columns:
    pct_null = 100 * df[col].isna().mean()
    profile.append(f"{col:<35}: {pct_null:5.1f}% nulos")
print('\n'.join(profile))

# Detecta valores faltantes en catálogos y genera SQL
f_operario = sorted(set(df['Operario'].dropna()) - set(personas.keys()))
f_referencia = sorted(set(df['Referencia'].dropna()) - set(referencias.keys()))
f_turno = sorted(set(df['Turno'].dropna()) - set(turnos.keys()))
f_maquina = sorted(set(df['Maquina'].dropna()) - set(maquinas.keys()))

print('\n--- RECOMENDACIÓN SQL PARA CATÁLOGOS ---')
print('INSERTS de OPERARIOS:')
for v in f_operario:
    print(f"INSERT INTO Personal (nombre_personal) VALUES ('{sql_escape(v.title())}');")

print('\nINSERTS de REFERENCIAS:')
for v in f_referencia:
    print(f"INSERT INTO ReferenciaProducto (nombre_referencia) VALUES ('{sql_escape(v.title())}');")

print('\nINSERTS de TURNOS:')
for v in f_turno:
    print(f"INSERT INTO Turno (descripcion_turno) VALUES ('{sql_escape(v)}');")

print('\nINSERTS de MAQUINAS:')
for v in f_maquina:
    print(f"INSERT INTO Maquina (nombre_maquina) VALUES ('{sql_escape(v)}');")

# Puedes agregar más, por ejemplo Subcodigos, Areas, Agente etc según tus campos y modelo
# Exportar NULL profiling a archivo
with open('profiling_datos_fuente.txt','w',encoding='utf8') as f:
    f.write('\n'.join(profile))
