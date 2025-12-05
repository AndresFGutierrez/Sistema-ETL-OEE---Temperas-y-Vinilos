# 📊 Sistema ETL OEE - Temperas y Vinilos

**Documentación Completa del Proceso de Implementación**

---

## 📖 Índice

1. [Descripción General](#descripción-general)
2. [Arquitectura del Sistema](#arquitectura-del-sistema)
3. [Requisitos Previos](#requisitos-previos)
4. [Guía de Instalación Paso a Paso](#guía-de-instalación-paso-a-paso)
5. [Estructura del Proyecto](#estructura-del-proyecto)
6. [Descripción de Archivos](#descripción-de-archivos)
7. [Flujo ETL Detallado](#flujo-etl-detallado)
8. [Solución de Problemas](#solución-de-problemas)

---

## 🎯 Descripción General

Sistema de **Business Intelligence Industrial** para el cálculo de **OEE (Overall Equipment Effectiveness)** en líneas de producción de temperas y vinilos. 

**Componentes:**
- ✅ Base de datos PostgreSQL normalizada (11 tablas)
- ✅ ETL automatizado en Python
- ✅ Dashboard Grafana para visualización
- ✅ Scripts de auditoría y validación

**Objetivo:** Transformar datos de producción desde Excel a un sistema analítico robusto que permita monitorear disponibilidad, rendimiento y calidad de maquinaria.

---

## 🏗️ Arquitectura del Sistema

```
┌─────────────────────────────────────────────────────────┐
│                    FLUJO DE DATOS                       │
└─────────────────────────────────────────────────────────┘

Excel (SEGUIMIENTO TEMPERAS Y VINILOS.xlsm)
                    ↓
           ETL Python (pandas)
                    ↓
         PostgreSQL Database
         ├── Dimensiones (catálogos)
         │   ├── Maquina
         │   ├── Personal
         │   ├── TipoParo
         │   └── ReferenciaProducto
         └── Hechos (transacciones)
             ├── Produccion (4,239 registros)
             └── DetalleParo (57 registros)
                    ↓
            Grafana Dashboard
            └── Métricas OEE
```

---

## ⚙️ Requisitos Previos

### Software Necesario

| Herramienta | Versión Mínima | Propósito |
|-------------|----------------|-----------|
| **PostgreSQL** | 12.x+ | Base de datos |
| **Python** | 3.8+ | ETL y procesamiento |
| **pgAdmin** | 4.x+ | Gestión BD (opcional) |
| **Grafana** | 9.x+ | Visualización |

### Librerías Python

Ver archivo `requirements.txt`:
```
pandas>=1.5.0
sqlalchemy>=1.4.0
psycopg2-binary>=2.9.0
openpyxl>=3.0.0
numpy>=1.23.0
```

---

## 🚀 Guía de Instalación Paso a Paso

### **PASO 1: Crear Base de Datos**

1. Abre **pgAdmin** o tu cliente PostgreSQL
2. Crea una nueva base de datos:

```sql
CREATE DATABASE temperasvinilos
    WITH 
    OWNER = postgres
    ENCODING = 'UTF8'
    CONNECTION LIMIT = -1;
```

3. Conéctate a la BD:
```bash
psql -U postgres -d temperasvinilos
```

---

### **PASO 2: Crear Estructura de Tablas**

Ejecuta el siguiente script SQL en orden:

```sql
CREATE TABLE Turno (
    id_turno SERIAL PRIMARY KEY,
    descripcion_turno VARCHAR(50) NOT NULL
);

CREATE TABLE Maquina (
    id_maquina SERIAL PRIMARY KEY,
    nombre_maquina VARCHAR(50) NOT NULL
);

CREATE TABLE ReferenciaProducto (
    id_referencia SERIAL PRIMARY KEY,
    nombre_referencia VARCHAR(100) NOT NULL
);

CREATE TABLE MaquinaReferencia (
    id SERIAL PRIMARY KEY,
    id_maquina INT REFERENCES Maquina(id_maquina),
    id_referencia INT REFERENCES ReferenciaProducto(id_referencia)
);

CREATE TABLE AreaImpacto (
    id_area SERIAL PRIMARY KEY,
    nombre_area VARCHAR(50) NOT NULL
);

CREATE TABLE TipoParo (
    id_tipo_paro SERIAL PRIMARY KEY,
    codigo VARCHAR(5) NOT NULL,
    descripcion VARCHAR(100) NOT NULL,
    area_impacto_id INT REFERENCES AreaImpacto(id_area)
);

CREATE TABLE SubCodigoParo (
    id_subcodigo_paro SERIAL PRIMARY KEY,
    tipo_paro_id INT REFERENCES TipoParo(id_tipo_paro),
    codigo VARCHAR(10),
    descripcion VARCHAR(100)
);

CREATE TABLE Agente (
    id_agente SERIAL PRIMARY KEY,
    descripcion VARCHAR(50) NOT NULL
);

CREATE TABLE Personal (
    id_personal SERIAL PRIMARY KEY,
    nombre_personal VARCHAR(100) NOT NULL,
    id_agente INT REFERENCES Agente(id_agente)
);

CREATE TABLE Produccion (
    id_produccion SERIAL PRIMARY KEY,
    fecha DATE NOT NULL,
    mes VARCHAR(20),
    anio INT,
    id_maquina INT REFERENCES Maquina(id_maquina),
    id_operario INT REFERENCES Personal(id_personal),
    id_referencia INT REFERENCES ReferenciaProducto(id_referencia),
    unidades_producidas_min INT,
    unidad_por_display INT,
    display_por_paca INT,
    pacas_producidas INT,
    horas_trabajadas DECIMAL(5,2),
    id_turno INT REFERENCES Turno(id_turno),
    horas_no_trabajadas DECIMAL(5,2),
    tipo_paro VARCHAR(100),
    observaciones_paro TEXT,
    tiempo_paro DECIMAL(5,2),
    observaciones_generales TEXT
);

CREATE TABLE DetalleParo (
    id_detalle_paro SERIAL PRIMARY KEY,
    id_produccion INT REFERENCES Produccion(id_produccion),
    id_tipo_paro INT REFERENCES TipoParo(id_tipo_paro),
    id_subcodigo_paro INT REFERENCES SubCodigoParo(id_subcodigo_paro),
    tiempo_paro_horas DECIMAL(5,2),
    tiempo_paro_minutos INT,
    observacion TEXT,
    id_area INT REFERENCES AreaImpacto(id_area),
    id_personal INT REFERENCES Personal(id_personal),
    causa TEXT  -- o FK a tabla de causales, si aplica
);

```

### **PASO 3: Poblar Tablas Maestras (Catálogos)**

Ejecuta el siguiente script SQL en orden:

```sql
--Turnos

INSERT INTO Turno (descripcion_turno) VALUES ('6am-2pm (Turno 1)');
INSERT INTO Turno (descripcion_turno) VALUES ('2pm-10pm (Turno 2)');
INSERT INTO Turno (descripcion_turno) VALUES ('10pm-6am (Turno 3)');
INSERT INTO Turno (descripcion_turno) VALUES ('6am-6pm');
INSERT INTO Turno (descripcion_turno) VALUES ('6pm-6am');
INSERT INTO Turno (descripcion_turno) VALUES ('6am-4:30pm');
INSERT INTO Turno (descripcion_turno) VALUES ('No aplica');

--Áreas de Impacto

INSERT INTO AreaImpacto (nombre_area) VALUES ('Mantenimiento');
INSERT INTO AreaImpacto (nombre_area) VALUES ('Producción');
INSERT INTO AreaImpacto (nombre_area) VALUES ('Calidad');
INSERT INTO AreaImpacto (nombre_area) VALUES ('Almacén de materias primas');
INSERT INTO AreaImpacto (nombre_area) VALUES ('Paro programado');
INSERT INTO AreaImpacto (nombre_area) VALUES ('Ventas');

--Tipos de Paro (con referencia a Área de Impacto)

INSERT INTO TipoParo (codigo, descripcion, area_impacto_id) SELECT '01', 'Falla del sistema electromecánico y/o de control', id_area FROM AreaImpacto WHERE nombre_area = 'Mantenimiento';
INSERT INTO TipoParo (codigo, descripcion, area_impacto_id) SELECT '02', 'Espera de soporte de mantenimiento', id_area FROM AreaImpacto WHERE nombre_area = 'Mantenimiento';
INSERT INTO TipoParo (codigo, descripcion, area_impacto_id) SELECT '03', 'Novedad en los sistemas de potencia (Aire, energía, vapor)', id_area FROM AreaImpacto WHERE nombre_area = 'Mantenimiento';
INSERT INTO TipoParo (codigo, descripcion, area_impacto_id) SELECT '04', 'Mantenimiento preventivo', id_area FROM AreaImpacto WHERE nombre_area = 'Mantenimiento';
INSERT INTO TipoParo (codigo, descripcion, area_impacto_id) SELECT '05', 'Ajuste operativo', id_area FROM AreaImpacto WHERE nombre_area = 'Producción';
INSERT INTO TipoParo (codigo, descripcion, area_impacto_id) SELECT '06', 'Limpieza por derrame operativo', id_area FROM AreaImpacto WHERE nombre_area = 'Producción';
INSERT INTO TipoParo (codigo, descripcion, area_impacto_id) SELECT '07', 'Alistamiento de máquina / Cambio de referencia', id_area FROM AreaImpacto WHERE nombre_area = 'Producción';
INSERT INTO TipoParo (codigo, descripcion, area_impacto_id) SELECT '08', 'Capacitación / Reunión', id_area FROM AreaImpacto WHERE nombre_area = 'Producción';
INSERT INTO TipoParo (codigo, descripcion, area_impacto_id) SELECT '09', 'Falta de operario', id_area FROM AreaImpacto WHERE nombre_area = 'Producción';
INSERT INTO TipoParo (codigo, descripcion, area_impacto_id) SELECT '10', 'Paro por ventaja/evacuación', id_area FROM AreaImpacto WHERE nombre_area = 'Producción';
INSERT INTO TipoParo (codigo, descripcion, area_impacto_id) SELECT '11', 'Reproceso', id_area FROM AreaImpacto WHERE nombre_area = 'Producción';
INSERT INTO TipoParo (codigo, descripcion, area_impacto_id) SELECT '12', 'Materia prima defectuosa o material de empaque no conforme', id_area FROM AreaImpacto WHERE nombre_area = 'Calidad';
INSERT INTO TipoParo (codigo, descripcion, area_impacto_id) SELECT '13', 'En espera por el aval del laboratorio de microbiología', id_area FROM AreaImpacto WHERE nombre_area = 'Calidad';
INSERT INTO TipoParo (codigo, descripcion, area_impacto_id) SELECT '14', 'Falta de materia prima', id_area FROM AreaImpacto WHERE nombre_area = 'Almacén de materias primas';
INSERT INTO TipoParo (codigo, descripcion, area_impacto_id) SELECT '15', 'Cambio de insumos (Roscadores, Oring, Etiquetas)', id_area FROM AreaImpacto WHERE nombre_area = 'Paro programado';
INSERT INTO TipoParo (codigo, descripcion, area_impacto_id) SELECT '16', 'Alimentación y aseo de la zona de trabajo y la máquina', id_area FROM AreaImpacto WHERE nombre_area = 'Paro programado';
INSERT INTO TipoParo (codigo, descripcion, area_impacto_id) SELECT '17', 'Pausa activa', id_area FROM AreaImpacto WHERE nombre_area = 'Paro programado';
INSERT INTO TipoParo (codigo, descripcion, area_impacto_id) SELECT '18', 'Paro de máquina', id_area FROM AreaImpacto WHERE nombre_area = 'Ventas';

--Agentes

INSERT INTO Agente (descripcion) VALUES ('Personal_de_mantenimiento');
INSERT INTO Agente (descripcion) VALUES ('Operarios');
INSERT INTO Agente (descripcion) VALUES ('Auxiliar_de_piso');
INSERT INTO Agente (descripcion) VALUES ('Personal_de_despachos');
INSERT INTO Agente (descripcion) VALUES ('Personal_de_calidad');
INSERT INTO Agente (descripcion) VALUES ('Supervisor');

--Personal de Mantenimiento (como ejemplo, puedes extender para más personal/roles)

INSERT INTO Personal (nombre_personal, id_agente) VALUES ('Carlos Arturo Arguello Monsalve', 1);
INSERT INTO Personal (nombre_personal, id_agente) VALUES ('Luis Carlos Mercado Mercado', 1);
INSERT INTO Personal (nombre_personal, id_agente) VALUES ('Juan David Osipina Rincon', 1);
INSERT INTO Personal (nombre_personal, id_agente) VALUES ('Juan Diego Albarracin Vanegas', 1);
INSERT INTO Personal (nombre_personal, id_agente) VALUES ('Jose Rafael Nuñez Mesa', 1);
INSERT INTO Personal (nombre_personal, id_agente) VALUES ('Gilberto De Jesus Zapata Herrera', 1);
INSERT INTO Personal (nombre_personal, id_agente) VALUES ('Chiry Novady Arboleda Sanchez', 1);
INSERT INTO Personal (nombre_personal, id_agente) VALUES ('Bayron Rua Bohorquez', 1);
INSERT INTO Personal (nombre_personal, id_agente) VALUES ('John Fredy Valencia Henao', 1);
INSERT INTO Personal (nombre_personal, id_agente) VALUES ('Daniel Hernney Cardona Jaramillo', 1);
INSERT INTO Personal (nombre_personal, id_agente) VALUES ('Juan Sebastian Arboleda Garcia', 1);

--Referencias de Producto (ejemplo, extiende según tu catálogo completo)

INSERT INTO ReferenciaProducto (nombre_referencia) VALUES ('Alocolor 22cc (6 col)');
INSERT INTO ReferenciaProducto (nombre_referencia) VALUES ('Alocolor 22cc (6 col)');
INSERT INTO ReferenciaProducto (nombre_referencia) VALUES ('Alocolor 22cc (6 col)');
INSERT INTO ReferenciaProducto (nombre_referencia) VALUES ('Alocolor 22cc (6 col)');

--Máquinas (ejemplo, extiende según tu catálogo completo)

INSERT INTO Maquina (nombre_maquina) VALUES ('Vinilos_1');
INSERT INTO Maquina (nombre_maquina) VALUES ('Vinilos_2');
INSERT INTO Maquina (nombre_maquina) VALUES ('Vinilos_3');
INSERT INTO Maquina (nombre_maquina) VALUES ('Vinilos_4');

```

---

### **PASO 4: Instalar Dependencias Python**

Navega a la carpeta del proyecto y ejecuta:

```bash
# Crear entorno virtual (recomendado)
python -m venv venv

# Activar entorno
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Instalar librerías
pip install -r requirements.txt
```

**Verificar instalación:**
```bash
pip list
```

---

### **PASO 5: Ejecutar Scripts de Auditoría**

Antes de ejecutar el ETL completo, valida la calidad de datos:

#### **5.1 Detectar Catálogos**
```bash
cd auditoria
python etl_detecta_catalogos.py
```
**Qué hace:** Verifica que todas las tablas maestra (Maquina, Personal, TipoParo, etc.) tengan datos.

**Salida esperada:**
```
Catálogos encontrados:
  - maquina: 4 registros
  - personal: 45 registros
  - tipoparo: 18 registros
```

---

#### **5.2 Verificar Valores Excel**
```bash
python etl_verifica_valores.py
```
**Qué hace:** Genera un CSV (`diagnostico_paros.csv`) con todos los valores de paros del Excel.

**Salida:** Archivo CSV con columnas: `fila`, `paro`, `codigo_valor`, `horas_valor`, `subcodigo_valor`

---

#### **5.3 Profiling de Inserts**
```bash
python etl_profiling_inserts.py
```
**Qué hace:** Simula cuántas filas se insertarán en Produccion y DetalleParo **sin hacer inserts reales**.

**Salida esperada:**
```
Filas simuladas:
  - Produccion: 4,239
  - DetalleParo: ~50-100
```

---

### **PASO 6: Ejecutar ETL Producción Completo**

Este es el script **PRINCIPAL** que carga todos los datos:

```bash
cd ..
python etl_produccion_completo.py
```

**Proceso interno:**
1. ✅ Lee Excel desde `SEGUIMIENTO TEMPERAS Y VINILOS Actividad.xlsm`
2. ✅ Limpia y normaliza campos (Fecha, Máquina, Operario)
3. ✅ Mapea FK (id_maquina, id_operario, id_turno, id_referencia)
4. ✅ Inserta en tabla `produccion` 
5. ✅ Procesa paros y subcodigos
6. ✅ Inserta en tabla `detalleparo`

**Salida esperada:**
```
================================================================================
INICIANDO ETL PRODUCCION - TEMPERAS Y VINILOS
================================================================================

[1] Leyendo datos desde Excel...
    Total filas en Excel: 8208
    Filas después de filtro: 4487

[2] Normalizando campos maestra...
[3] Cargando catálogos de la BD...
[4] Preparando DataFrame para Produccion...
[5] Mapeando Foreign Keys...
    Filas con FK completos: 4239

[6] Insertando datos en tabla Produccion...
    ✓ registros insertados en Produccion

[7] Procesando DetalleParo...
    ✓ registros insertados en DetalleParo

================================================================================
ETL COMPLETADO EXITOSAMENTE
================================================================================
```

---

### **PASO 7: Validar Carga de Datos**

Ejecuta estas queries en PostgreSQL:

```sql
-- Contar registros
SELECT 
  'produccion' as tabla, COUNT(*) as registros FROM produccion
UNION ALL
SELECT 'detalleparo', COUNT(*) FROM detalleparo;

-- Ver distribución por máquina
SELECT 
  m.nombre_maquina,
  COUNT(*) as registros
FROM produccion p
JOIN maquina m ON p.id_maquina = m.id_maquina
GROUP BY m.nombre_maquina;

-- Ver paros por tipo
SELECT 
  tp.descripcion,
  COUNT(*) as frecuencia
FROM detalleparo dp
JOIN tipoparo tp ON dp.id_tipo_paro = tp.id_tipo_paro
GROUP BY tp.descripcion
ORDER BY frecuencia DESC;
```

---

## 📁 Estructura del Proyecto

```
Proyecto Temperas y Vinilos/
│
├── AUDITORÍA & DEBUG/
│   ├── detecta_catalogos.py             → Validación de catálogos
│   ├── profiling_inserts.py             → Simulación de inserts
│   └── verifica_valores.py              → Auditoría de Excel
│
├── CONFIG/
│   └── requirements.txt                 → Dependencias Python
│
├── DATOS/
│   ├── diagnostico_paros.csv            → Datos de paros de producción
│   ├── P-MTO-21-V1_Registro_paros_de_produccion.xlsx  → Registro de paros
│   └── profiling_datos_fuente.txt       → Datos fuente para profiling
│
├── DOCUMENTACIÓN/
│   └── Documentacion Base de Datos.docx → Modelo relacional y explicación
│
├── PRODUCCIÓN (Ejecutables)/
│   └── etl_produccion_completo.py       → ⭐ ETL PRINCIPAL
│
├── README.md                            → Esta documentación

```

---

## 🔧 Descripción de Archivos

### **Scripts ETL**

| Archivo | Propósito | Cuándo Ejecutar |
|---------|-----------|-----------------|
| `etl_produccion_completo.py` | **ETL Principal** - Carga Produccion + DetalleParo | ⭐ Siempre (después de auditoría) |
| `etl_detecta_catalogos.py` | Verifica tablas maestras pobladas | Antes del ETL |
| `etl_verifica_valores.py` | Genera CSV diagnóstico de paros | Antes del ETL |
| `etl_profiling_inserts.py` | Simula inserts sin escribir en BD | Opcional (validación) |

### **Archivos SQL**

| Archivo | Propósito |
|---------|-----------|
| `create_tables.sql` | Crea 11 tablas del modelo relacional |
| `insert_catalogos.sql` | Inserts de Turno, Maquina, Personal, TipoParo |
| `inserts_50_paros.sql` | 50 registros de prueba para DetalleParo |

### **Datos**

| Archivo | Descripción |
|---------|-------------|
| `SEGUIMIENTO TEMPERAS Y VINILOS Actividad.xlsm` | Excel maestro con 8,208 filas de producción |
| `tablas-predeterminadas.xlsx` | Valores catálogos (opcional si usas SQL) |

---

## 🔄 Flujo ETL Detallado

### **Extracción**
- Lee Excel desde fila 9 (header_row=8)
- Columnas: Fecha, Maquina, Operario, Referencia, Horas, Paros, etc.

### **Transformación**
1. **Limpieza:**
   - Filtro: solo filas con Fecha, Máquina y Operario válidos
   - Normalización: texto a UPPER(), quitar espacios
   
2. **Mapeo FK:**
   - `Maquina` → `id_maquina` (lookup en tabla maquina)
   - `Operario` → `id_operario` (lookup en tabla personal)
   - `Turno` → `id_turno`
   - `Referencia` → `id_referencia`

3. **Validación:**
   - Dropna: elimina filas sin FK críticos
   - De 4,487 → 4,239 filas válidas

4. **Procesamiento Paros:**
   - Lee columnas: "Codigo de paro 1" a "Codigo de paro 18"
   - Lee horas: "Codigo 1 en horas" a "Codigo 18 en horas"
   - Convierte horas → minutos
   - Filtra: solo códigos != "No aplica", NULL, "Sin especificar"

### **Carga**
1. **Produccion:**
   - to_sql() con método 'multi'
   - 4,239 filas insertadas

2. **DetalleParo:**
   - Loop por cada paro válido
   - Inserta con id_produccion mapeado
   - ~1000-2000 registros (depende de datos reales)


---

## 📞 Contacto y Soporte

**Autor:** Andres Gutierrez
**Fecha:** Noviembre 2025  
**Versión:** 1.0

---

## 📚 Referencias

- [Documentación PostgreSQL](https://www.postgresql.org/docs/)
- [Pandas User Guide](https://pandas.pydata.org/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- Procedimiento P-MTO-21: Registro de Paros de Producción

---
