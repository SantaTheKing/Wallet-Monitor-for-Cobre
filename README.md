# WalletMonitor - Sistema de Monitoreo de Transacciones TRON

Sistema de monitoreo y análisis de transacciones de wallets TRON que procesa archivos JSON locales, detecta anomalías y genera alertas basadas en reglas configurables.

## Dashboard:
Analisis BI de transacciones Tron: métricas clave, patrones de actividad y alertas automáticas:
[🔗 Ver Dashboard en Power BI](https://app.powerbi.com/view?r=eyJrIjoiMzAwMjEzMzAtYzRmMy00MWU1LTkzNGQtOTQwNTE3M2E4ZWZiIiwidCI6IjYxMmVmMjI1LTZmZTgtNGM3Mi1hNjg5LTdlYWM5OTk2ODJlZCIsImMiOjR9)

## Descripción

WalletMonitor es una herramienta que:
- Lee archivos JSON de transacciones Tron desde archivos locales
- Normaliza y fusiona transacciones de múltiples fuentes
- Almacena datos en SQLite (simulando Snowflake)
- Aplica reglas de monitoreo configurables
- Detecta anomalías en patrones de transacciones
- Exporta alertas y anomalías a archivos JSON

## Requisitos

### Software Requerido
- Python 3.7+
- SQLite3 (incluido con Python)

### Dependencias Python
```bash
pip install sqlite3 json datetime decimal statistics uuid pathlib
```

### Estructura de Archivos JSON
Los archivos JSON deben contener transacciones en formato TronGrid con campos como:
- `txID` o `hash`: ID de transacción
- `block_timestamp` o `timestamp`: Timestamp de la transacción
- `ownerAddress` o `from_address`: Dirección origen
- `toAddress` o `to_address`: Dirección destino
- `amount` o `value`: Cantidad transferida
- `tokenInfo`: Información del token (opcional)

## Archivos del Proyecto

```
WalletMonitor/
├── cobre2.py                    # Script principal del monitor
├── Jsons/                       # Carpeta con archivos JSON de transacciones
│   ├── transactions_TU4vEruv*.json
│   ├── transactions_TWpqsYjA*.json
│   └── ...
├── alerts.json                  # Archivo de salida con alertas
├── anomalies.json              # Archivo de salida con anomalías
├── trongrid_monitor.db         # Base de datos SQLite (generada)
└── README.md                   # Documentación proyecto
```

### Descripción de Archivos

- **cobre2.py**: Script principal que contiene toda la lógica de procesamiento
- **Jsons/**: Directorio que contiene archivos JSON con datos de transacciones
- **alerts.json**: Archivo de salida con alertas generadas por reglas
- **anomalies.json**: Archivo de salida con anomalías detectadas
- **trongrid_monitor.db**: Base de datos SQLite donde se almacenan las transacciones

## Configuración

### Variables Configurables en cobre2.py

```python
# Rutas de archivos
DATA_PATH = Path("C:/Users/alejo/OneDrive/Documentos/WalletMonitor/Jsons")
ALERTS_JSON = "C:/Users/alejo/OneDrive/Documentos/WalletMonitor/alerts.json"
ANOMALIES_JSON = "C:/Users/alejo/OneDrive/Documentos/WalletMonitor/anomalies.json"

# Wallets a monitorear
WALLETS_TO_MONITOR = [
    "TU4vEruvZwLLkSfV9bNw12EJTPvNr7Pvaa",
    "TWpqsYjAw7rFPmWeZcwKQanCS6Kk8f5dhT"
]

# Umbrales de alertas
DEFAULT_THRESHOLDS = {
    "transaction_count": {"7d": 20, "30d": 80},
    "transaction_volume": {"7d": Decimal('10000'), "30d": Decimal('40000')}
}

# Parámetros de detección de anomalías
ANOMALY_PARAMS = {"large_tx_multiplier": 10, "spike_factor": 3}
```

## Cómo Ejecutar

### Ejecución Básica
```bash
python cobre2.py
```

### Ejecución Paso a Paso

1. **Preparar datos**: Colocar archivos JSON en la carpeta `Jsons/`
2. **Configurar wallets**: Editar `WALLETS_TO_MONITOR` en el script
3. **Ajustar umbrales**: Modificar `DEFAULT_THRESHOLDS` según necesidades
4. **Ejecutar**: `python cobre2.py`
5. **Revisar resultados**: Verificar `alerts.json` y `anomalies.json`

### Salida del Programa
```
Cargando transacciones desde JSON local...
✅ TU4vEruvZwLLkSfV9bNw12EJTPvNr7Pvaa: 1350 transacciones cargadas desde 3 archivos
✅ TWpqsYjAw7rFPmWeZcwKQanCS6Kk8f5dhT: 81 transacciones cargadas desde 2 archivos
Evaluando reglas y anomalías...
✅ Guardado alerts.json (4 items)
✅ Guardado anomalies.json (150 items)
✅ Pipeline completado (modo offline).
```

## Esquema SQL y Ejemplos

### Esquema de Base de Datos

```sql
CREATE TABLE transactions (
    id TEXT PRIMARY KEY,
    tx_id TEXT,
    timestamp_utc TEXT, /* ISO UTC */
    from_address TEXT,
    to_address TEXT,
    token TEXT,
    amount DECIMAL,
    raw_json TEXT
);
```

### Ejemplo de Inserción
```sql
INSERT INTO transactions VALUES (
    'uuid-generated-id',
    'be6914ffe67fa4316b9e926e25ed5ec9bd8b57e726e569c214359b12a28a293f',
    '2025-10-07T15:30:45Z',
    'TU4vEruvZwLLkSfV9bNw12EJTPvNr7Pvaa',
    'TWpqsYjAw7rFPmWeZcwKQanCS6Kk8f5dhT',
    'TRX',
    '18.574702',
    '{"block_timestamp": 1728315045000, "amount": 18574702, ...}'
);
```

## Ejemplos de Alertas y Anomalías

### Ejemplo de Alertas (alerts.json)
```json
[
  {
    "wallet": "TU4vEruvZwLLkSfV9bNw12EJTPvNr7Pvaa",
    "rule": "transaction_count_7d",
    "value": "1350",
    "threshold": 20.0,
    "timestamp": "2025-10-08T00:36:06.180307Z"
  },
  {
    "wallet": "TWpqsYjAw7rFPmWeZcwKQanCS6Kk8f5dhT",
    "rule": "transaction_volume_7d",
    "value": "92998342.930446",
    "threshold": 10000.0,
    "timestamp": "2025-10-08T00:36:06.180307Z"
  }
]
```

### Ejemplo de Anomalías (anomalies.json)
```json
[
  {
    "wallet": "TU4vEruvZwLLkSfV9bNw12EJTPvNr7Pvaa",
    "anomaly_type": "large_transaction",
    "transaction_id": "e8c0a5d75745cacbc4ae5a841a20e26e55dbd6b0e7b450b1ab1cb35db2b739ed",
    "amount": 1997.44028,
    "reason": "Amount is 1997.44028 larger than historical median"
  },
  {
    "wallet": "TWpqsYjAw7rFPmWeZcwKQanCS6Kk8f5dhT",
    "anomaly_type": "large_transaction",
    "transaction_id": "7a87e1867331e1ceb2cd1663710c93469e0b494fe4ead8e23dbb4f0b464b368c",
    "amount": 10324097.505394,
    "reason": "Amount is 10324097.505394 larger than historical median"
  }
]
```

## Funcionalidades Principales

### 1. Carga y Normalización de Datos
- Auto-detección de archivos JSON por wallet
- Normalización de diferentes formatos de TronGrid
- Deduplicación de transacciones
- Conversión automática de timestamps a UTC ISO

### 2. Reglas de Monitoreo
- **Conteo de transacciones**: Alertas por volumen de transacciones en 7d/30d
- **Volumen de transacciones**: Alertas por monto total transferido en 7d/30d
- Umbrales configurables por regla y período

### 3. Detección de Anomalías
- **Transacciones grandes**: Detecta transacciones que superan 10x la mediana histórica
- **Análisis estadístico**: Usa mediana de los últimos 30 días como baseline
- **Razones detalladas**: Explica por qué se considera una anomalía

### 4. Exportación de Resultados
- Formato JSON estándar para alertas y anomalías
- Timestamps UTC para todas las detecciones
- Información detallada para análisis posterior

## Personalización

### Agregar Nuevas Reglas
```python
def evaluate_custom_rule(conn, wallet, threshold):
    # Implementar lógica personalizada
    # Retornar True si se debe generar alerta
    pass
```

### Modificar Detección de Anomalías
```python
# Cambiar multiplicador para transacciones grandes
ANOMALY_PARAMS = {"large_tx_multiplier": 5}  # Más sensible

# Agregar nuevos tipos de anomalías
def detect_frequency_anomaly(transactions):
    # Implementar detección de patrones de frecuencia
    pass
```

### Configurar Nuevos Tokens
El sistema detecta automáticamente tokens desde `tokenInfo` en los JSON, pero se puede personalizar:
```python
def normalize_token_info(token_data):
    # Lógica personalizada para tokens específicos
    return token_symbol
```

## Troubleshooting

### Problemas Comunes

1. **No se encuentran archivos JSON**
   - Verificar que la ruta `DATA_PATH` sea correcta
   - Asegurar que los archivos sigan el patrón de nombres esperado

2. **Errores de formato JSON**
   - Validar que los archivos JSON sean válidos
   - Verificar que contengan los campos requeridos

3. **Base de datos bloqueada**
   - Cerrar otras conexiones a `trongrid_monitor.db`
   - Eliminar el archivo `.db` para recrear la base

4. **Memoria insuficiente**
   - Procesar archivos más pequeños
   - Implementar procesamiento por lotes

### Logs y Debugging
El sistema imprime información de progreso. Para más detalles, agregar:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```
### Etapas en las que se utilizó IA y su propósito

| Etapa | Uso de IA | Descripción del aporte |
|-------|------------|-------------------------|
| **1. Diseño del pipeline** | Conceptualización y estructura | Se utilizó IA para definir la arquitectura modular del script (`extract → transform → load → analyze → export`). |
| **2. Estructura del código base** | Generación inicial de funciones | Se generó la base del script Python con funciones separadas para: lectura de JSON, inserción en SQLite, evaluación de reglas y guardado de resultados. |
| **3. Normalización de datos JSON** | Asistencia técnica | La IA ayudó a crear funciones robustas como `safe_get_nested()` y `normalize_amount_raw()` para manejar estructuras JSON heterogéneas y prevenir errores. |
| **4. Lógica de análisis y detección de anomalías** | Optimización de reglas | La IA colaboró en el diseño de umbrales (por número de transacciones y volumen) y detección de valores atípicos usando mediana y multiplicadores (`large_tx_multiplier`). |
| **5. Documentación y trazabilidad** | Explicaciones técnicas y formato | Se utilizó IA para redactar *docstrings*, comentarios, y esta documentación con un lenguaje formal y claro. |

### Ejemplos de interacciones con IA

A continuación, se muestran fragmentos representativos de las conversaciones mantenidas con la IA (ChatGPT, Amazon Q, Perplexity y Gemini) durante el desarrollo del proyecto.

#### Ejemplo 1 – Diseño del pipeline
**Prompt:**  
> “Explícame paso a paso cómo estructurar un pipeline en Python para monitorear transacciones de blockchain y generar alertas.”

**Respuesta (resumen):**  
> “El pipeline debe incluir 5 fases: extracción (API/JSON), transformación a un esquema uniforme, carga en base de datos (SQLite o Snowflake), monitoreo con reglas configurables, y exportación de alertas y anomalías a JSON.”

---

####  Ejemplo 2 – Normalización de datos JSON
**Prompt:**  
> “Haz una función en Python que busque todos los JSON de una carpeta que contengan el nombre de una wallet en el nombre del archivo.”

**Respuesta (resumen):**  
> “Crea una función find_json_files_for_wallet(wallet) que use pathlib para buscar en una carpeta todos los archivos cuyo nombre contenga la dirección de la wallet (por ejemplo *{wallet}*.json). Devuelve una lista de rutas únicas, evitando duplicados.”
> “Crea una función `safe_get_nested()` que recorra claves dinámicamente dentro de diccionarios y listas. Si alguna clave no existe, devuelve `None` en lugar de generar un error.”

---

#### Ejemplo 3 – Reglas de monitoreo
**Prompt:**  
> “¿Qué metodo estadistico simple puedo usar para detectar transacciones anómalas sin usar machine learning?”

**Respuesta (resumen):**  
> “Tipo de regla: Detección de valores atípicos basada en la mediana y un multiplicador (large_tx_multiplier).”

---

#### Ejemplo 4 – Documentación técnica
**Prompt:**  
> “Ayúdame a redactar la documentación de la prueba de manera clara y formal para incluir en mi entrega técnica.”

**Respuesta (resumen):**  
> “La IA ayudó a estructurar y redactar el archivo README.md, organizando secciones técnicas, explicaciones de funciones y descripción del flujo general del pipeline para una presentación clara y profesional.”

### Resultado del uso de IA

Gracias al apoyo de IA, se logró:

- Un código limpio, modular y documentado.  
- Un flujo de análisis reproducible y auditable.  
- Implementar una simulación de monitoreo tipo **Snowflake** usando **SQLite** y archivos **JSON** locales.  
- Acelerar el desarrollo técnico, reduciendo iteraciones manuales y errores de lectura o estructura de datos.  

---

### Límites del uso de IA

- No se usó IA para generar ni modificar datos reales.  
- Las decisiones sobre umbrales, estructuras y pruebas fueron validadas manualmente.  
- El uso de IA se limitó a **asistencia técnica, estructuración y documentación**.


