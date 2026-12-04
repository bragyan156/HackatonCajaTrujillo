# Propuesta general del sistema — Caja Trujillo

Al 4 de diciembre de 2026 · Versión editable: [Claude Docs](https://claude.ai/artifact/CMJHQfJXxXcKggw9MShrgY)

## Resumen ejecutivo

CAUCE es una plataforma preventiva que avisa a Caja Trujillo, con hasta 6 meses de anticipación, qué clientes van a caer en atraso por lluvias e inundaciones y cuánto costará en provisiones SBS. Con la cartera de prueba (S/ 50,1 millones), anticipa S/ 694 168 de gasto adicional en provisiones a 6 meses y señala a 102 clientes (4,1 %) con alta probabilidad de empeorar.

El sistema combina dos modelos de machine learning ya entrenados:

1. **Modelo climático**: probabilidad de emergencia por lluvias en cada distrito, mes a mes (ROC-AUC 0,855 a un mes).
2. **Modelo crediticio-climático**: probabilidad de que cada crédito empeore de categoría SBS (AUC de deterioro 0,883, frente a 0,660 de la línea base).

Con esos resultados, el asesor sabe a quién visitar primero y el jefe de zona sabe cuánto provisionar y dónde intervenir. La cartera usada hoy es sintética; los datos de clima son reales.

## Problemática que soluciona

Hoy la caja se entera del daño climático cuando el cliente ya está en mora: la provisión se constituye tarde y el asesor actúa de forma reactiva. En la serie de prueba, la morosidad pasa de cerca del 4 % en meses normales a cerca del 9 % en abril de 2023 y al 7,5 % en abril de 2025, después de cada temporada de lluvias.

- **Riesgo climático invisible para el crédito.** Las lluvias, huaicos e inundaciones de la costa norte paralizan negocios agrícolas, de transporte y de comercio. Esa información (SENAMHI, INDECI, ENFEN, CENEPRED) existe, pero no está cruzada con la cartera.
- **Provisiones que sorprenden.** El gasto en provisiones SBS sube de golpe cuando los créditos migran de Normal a CPP o peor, sin un pronóstico que permita planificarlo.
- **Asesores sin priorización.** Cada asesor tiene decenas de clientes y no sabe a cuáles atender primero ni por qué.
- **Gestión sin trazabilidad.** Las visitas, fotos del negocio y cuadernos de ventas no quedan registrados de forma que el jefe pueda verificar la situación real del cliente.

El reto lo resume así: "el asesor necesita la alerta **antes** de que el cliente entre en mora severa".

## Cómo funciona el negocio

Caja Trujillo presta a micro y pequeñas empresas y a personas, a través de agencias agrupadas por zona; cada cliente tiene un asesor que lo origina, lo cobra y lo visita. La demo cubre la Zona Norte (La Libertad y Lambayeque).

**Clientes y productos**

- Tipos de persona: natural con negocio, natural dependiente y jurídica.
- Segmentos: microempresa, pequeña empresa y consumo, en rubros como bodega, restaurante, transporte de carga o cultivo de arroz.
- Productos: capital de trabajo, activo fijo, campaña y personal, en soles o dólares.

**Calificación y provisiones SBS (Res. SBS 11356-2008)**

La SBS obliga a clasificar a cada deudor según sus días de atraso y a reservar una provisión que depende de la categoría, el tipo de crédito y la garantía. Cuanto peor la categoría, mayor la provisión y menor la utilidad del periodo.

| Días de atraso (micro, pequeña, consumo) | Categoría SBS                   |
| ---------------------------------------- | ------------------------------- |
| 0 a 8                                    | Normal                          |
| 9 a 30                                   | CPP (con problemas potenciales) |
| 31 a 60                                  | Deficiente                      |
| 61 a 120                                 | Dudoso                          |
| Más de 120                               | Pérdida                         |

**Personas que operan**

- **Asesor de negocios**: gestiona su cartera de clientes, hace contacto preventivo y visitas, y propone reprogramaciones o refinanciaciones.
- **Jefe de zona**: supervisa a los asesores y agencias, sigue la morosidad y planifica las provisiones.

**Herramientas de apoyo al cliente**: contacto preventivo, visita, reprogramación (con periodo de gracia) y refinanciación. Cada intervención se verifica en tres niveles: remota, con evidencia digital o con visita presencial.

## Qué hace el sistema

CAUCE tiene seis módulos; el asesor ve solo sus propios clientes y el jefe ve toda la zona.

| Módulo               | Qué hace                                                                                                                   | Quién lo usa                     |
| -------------------- | -------------------------------------------------------------------------------------------------------------------------- | -------------------------------- |
| Tu trabajo de hoy    | Lista de clientes por atender, saldo en juego, evidencias por revisar y clientes por nivel de riesgo                       | Asesor                           |
| Monitor de riesgos   | Probabilidad de emergencia por lluvias por agencia y distrito, mes pico, clientes y saldo expuesto                         | Asesor y jefe                    |
| Cartera y expediente | Ficha de cada cliente con su semáforo de riesgo y la pestaña Gestión para registrar contactos y evidencias                 | Asesor y jefe                    |
| Evidencias con IA    | Sube fotos del negocio, boletas, facturas o cuadernos de ventas; la IA extrae los montos, el asesor los corrige y confirma | Asesor (registra), jefe (revisa) |
| Estado de la cartera | Indicadores de la zona, equipo de asesores, tabla y mapa de agencias                                                       | Jefe                             |
| Reportes e impacto   | Pronóstico de provisiones a 1–6 meses, filtrable por zona, agencia, asesor, rubro y tipo de crédito; exportación CSV       | Jefe                             |

**Semáforo del cliente**, según la probabilidad de deterioro del modelo crediticio:

- Crítico: 50 % o más.
- Vulnerable: 20 % a 50 %.
- Expuesto: 5 % a 20 %.
- Bajo: menos de 5 %.

El acceso es por usuario y rol: hoy existen 35 cuentas de asesores de la Zona Norte.

## Mapa del sistema

Los modelos viven en el núcleo y llegan a cada rol a través de la API.

```mermaid
flowchart TB
    asesor["Asesor<br/>ve sus clientes"] --> web
    jefe["Jefe de zona<br/>ve toda la zona"] --> web
    web["Web CAUCE<br/>React · vistas de asesor y jefe · login con Supabase"] --> api
    api["API FastAPI<br/>/api/v1 · token JWT · filtra por rol · caché 5 min"] --> core

    subgraph core["Núcleo de negocio (packages/core): reglas y modelos"]
        clima["Modelo climático<br/>CatBoost, 1–6 meses<br/>lluvia por distrito"]
        credito["Modelo crediticio<br/>CatBoost, 7 tramos<br/>provisiones SBS"]
        cartera["Cartera<br/>vistas por rol<br/>semáforo y monitor"]
        evidencias["Evidencias<br/>fotos y documentos<br/>lectura con IA"]
    end

    core --> db["Supabase Postgres<br/>27 tablas · reglas SBS en SQL<br/>pronósticos y fotos"]
    core --> ia["IA de extracción<br/>lee boletas y cuadernos<br/>servicio externo"]
    worker["Worker (Celery + Redis)<br/>entrena y corre los modelos<br/>procesa las evidencias"] --> core
    worker --> db
    fuentes["Fuentes de datos<br/>Clima real: SENAMHI, INDECI, ENFEN, CENEPRED<br/>Cartera: sintética hoy, extracto real de la caja después"] --> worker

    classDef modelo stroke-width:2px,stroke:#2f6fd6,fill:#e6eefb
    class clima,credito modelo
```

El worker entrena y corre los modelos con datos de clima y cartera y guarda los resultados en Supabase; la API los lee, los filtra por rol y los entrega a la web.

Stack: monorepo Turborepo (pnpm) y uv (Python 3.12), arquitectura hexagonal, Docker Compose para desarrollo y producción, y CI con lint, tipos, tests, build y pruebas end-to-end.

## Flujo del sistema

El pronóstico de lluvias termina en una lista de clientes y una provisión.

```mermaid
flowchart LR
    d["1. Datos<br/>clima real mensual<br/>cartera de créditos"] --> m1["2. Modelo climático<br/>prob. de lluvias por<br/>distrito, 1–6 meses"]
    m1 --> m2["3. Modelo crediticio<br/>prob. de cada tramo<br/>de atraso por crédito"]
    m2 --> sbs["4. Reglas SBS<br/>categoría esperada<br/>y provisión"]
    sbs --> base["5. Base y API<br/>corrida guardada<br/>filtrada por rol"]
    base --> jefe["6a. Jefe de zona<br/>provisiones 1–6 meses<br/>zonas y agencias"]
    base --> asesor["6b. Asesor<br/>lista priorizada<br/>por semáforo"]
    asesor --> contacto["7. Contacto o visita<br/>preventivo, antes<br/>de las lluvias"]
    contacto --> evid["8. Evidencia con IA<br/>foto o documento;<br/>la IA extrae montos"]
    evid --> rev["9. Revisión<br/>asesor confirma,<br/>jefe ve el resumen"]

    classDef modelo stroke-width:2px,stroke:#2f6fd6,fill:#e6eefb
    class m1,m2 modelo
```

Los pasos 1 a 5 corren en el worker y hoy se ejecutaron una vez, con datos hasta 2025-12; los pasos 6 a 9 ocurren cada día en la web. Falta programar la corrida mensual para que el ciclo se repita solo.

## Los dos modelos de machine learning

Ambos modelos están entrenados con CatBoost y ganaron frente a XGBoost, LightGBM, regresión logística y líneas base sin ML. El modelo climático alimenta al crediticio: su probabilidad de lluvias es una de las variables de cada crédito.

|                        | Modelo 1: climático                                                                                                         | Modelo 2: crediticio-climático                                                                                |
| ---------------------- | --------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| Pregunta que responde  | ¿Habrá una emergencia por lluvias en este distrito en el mes t+h?                                                           | ¿En qué tramo de atraso estará este crédito en t+h?                                                           |
| Nivel                  | Distrito × mes (1 891 distritos)                                                                                            | Crédito × mes                                                                                                 |
| Horizonte              | 1 a 6 meses, un modelo por horizonte                                                                                        | 1 a 6 meses                                                                                                   |
| Variables              | 49: lluvia observada y su anomalía (SENAMHI), El Niño (ENFEN), historial de emergencias (INDECI), vulnerabilidad (CENEPRED) | 34: atraso, cuota/ingreso, endeudamiento externo, reprogramaciones, rubro, y 4 variables del modelo climático |
| Datos de entrenamiento | 521 916 filas, 2003–2025, clima real                                                                                        | 155 542 filas mensuales, 2021–2025, cartera sintética                                                         |
| Resultado en prueba    | ROC-AUC 0,855 y PR-AUC 0,571 a 1 mes (mejor línea base: PR-AUC 0,419)                                                       | AUC de deterioro 0,883 (línea base 0,660); acierto de categoría SBS 93,9 %                                    |
| Salida                 | Probabilidad y estado de la zona: crítico (≥ 70 %), alto (≥ umbral de alerta, ~40 %), medio, bajo                           | Probabilidad de cada tramo, categoría SBS esperada, provisión requerida y gasto esperado                      |

**Qué aporta el clima al riesgo crediticio.** La alerta climática sube la probabilidad de deterioro +11,5 puntos en hortalizas y frutas, +9,7 en arroz y +8,1 en pesca, frente a +1,4 a +1,7 en asalariados. Las variables más influyentes son la relación cuota/ingreso, el tramo actual y los días de atraso.

**Cálculo de la provisión esperada**, para cada crédito y ventana:

1. El modelo 1 da la probabilidad de emergencia en el distrito del cliente.
2. El modelo 2 da la probabilidad de cada tramo de atraso.
3. Las reglas SBS convierten cada tramo en categoría y en tasa de provisión.
4. Gasto esperado = provisión requerida esperada − provisión constituida hoy.

Un cliente se marca como **afectado** si su probabilidad de terminar en una categoría peor que la actual llega al 50 % en algún mes de la ventana.

## Valor agregado para el negocio

El principal valor es concentrar el esfuerzo: en la cartera de prueba, solo 102 clientes (4,1 %) superan el 50 % de probabilidad de empeorar de categoría en los próximos 6 meses, y el gasto adicional esperado en provisiones es un 30 % de lo ya constituido (S/ 694 168 sobre S/ 2 281 267).

| Para quién          | Valor                                  | Cómo lo entrega CAUCE                                                                                                          |
| ------------------- | -------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| Gerencia y finanzas | Provisiones planificadas, no sorpresas | Pronóstico del gasto en provisiones mes a mes, hasta 6 meses, con error de +1,4 % frente a lo realmente requerido en la prueba |
| Riesgos             | Riesgo climático medido por crédito    | Probabilidad de deterioro que ya incluye el clima pronosticado del distrito y la sensibilidad del rubro                        |
| Jefe de zona        | Saber dónde intervenir                 | Zonas, agencias y asesores ordenados por gasto esperado y clientes afectados                                                   |
| Asesor              | Saber a quién atender hoy              | Lista priorizada por semáforo y saldo en juego, con el porqué del riesgo                                                       |
| Cliente             | Apoyo antes de caer en mora            | Contacto preventivo, reprogramación o refinanciación antes de la temporada de lluvias                                          |
| Control interno     | Trazabilidad de cada gestión           | Evidencias con fotos y documentos leídos por IA y confirmados por el asesor                                                    |

A esto se suma el ahorro operativo: el asesor deja de revisar toda su cartera y el registro de ventas del cliente se digitaliza desde una foto.

La pérdida evitable con intervención todavía no está medida: la cifra de 80 % que muestra la pantalla es un supuesto, no un resultado del modelo.

## Principales KPIs

El KPI que guía todo es el **gasto esperado en provisiones**: S/ 47 992 a 1 mes, S/ 316 809 a 3 meses y S/ 694 168 a 6 meses en la cartera de prueba.

**KPIs de negocio**

| KPI                                     | Definición                                                                         | Pantalla             | Estado                                 |
| --------------------------------------- | ---------------------------------------------------------------------------------- | -------------------- | -------------------------------------- |
| Gasto esperado en provisiones (S/)      | Provisión requerida esperada − provisión constituida hoy, por ventana de 1–6 meses | Reportes e impacto   | En pantalla                            |
| Provisión requerida esperada (S/)       | Suma de la provisión SBS de la categoría esperada de cada crédito                  | Reportes e impacto   | En pantalla                            |
| Clientes afectados (n, %)               | Clientes con ≥ 50 % de probabilidad de empeorar de categoría                       | Reportes e impacto   | En pantalla                            |
| Saldo con atraso (S/)                   | Saldo de capital de créditos con días de atraso                                    | Estado de la cartera | En pantalla                            |
| Cartera al día (%)                      | Saldo sin atraso / saldo total                                                     | Estado de la cartera | En pantalla                            |
| Saldo vulnerable o crítico (S/)         | Saldo de clientes en semáforo vulnerable o crítico                                 | Estado de la cartera | En pantalla                            |
| Saldo expuesto al clima (S/)            | Saldo de clientes en distritos con alerta de lluvias                               | Monitor de riesgos   | En pantalla                            |
| Clientes por atender (n)                | Clientes del asesor que requieren gestión                                          | Tu trabajo de hoy    | En pantalla                            |
| Gestiones registradas y cerradas (n)    | Contactos e intervenciones con resultado                                           | Reportes e impacto   | En pantalla, con datos de demostración |
| Morosidad (%)                           | Saldo con más de 8 días de atraso / saldo total                                    | —                    | Pendiente                              |
| Cartera reprogramada y refinanciada (%) | Saldo reprogramado o refinanciado / saldo total                                    | —                    | Pendiente                              |
| Migración entre categorías SBS          | Créditos que pasan de Normal a CPP o peor, por mes                                 | —                    | Pendiente                              |
| Pérdida evitable (S/)                   | Diferencia de provisión entre escenarios con y sin intervención                    | —                    | Pendiente                              |
| Tasa de intervención efectiva (%)       | Intervenciones con resultado efectivo / intervenciones realizadas                  | —                    | Pendiente                              |

**KPIs de los modelos**, para vigilar que sigan siendo confiables:

- Modelo climático: PR-AUC y ROC-AUC por horizonte, y Brier calibrado (0,108 a 1 mes en 2025).
- Modelo crediticio: AUC de deterioro, acierto de categoría SBS y desvío entre provisión esperada y real (+1,4 % en la prueba).

## Estado actual, riesgos y próximos pasos

Los dos modelos ya están entrenados y una corrida completa (datos hasta 2025-12) ya está cargada en la base y visible en la web. Lo que falta es convertir esa corrida única en un proceso que se repita cada mes y cerrar las pantallas que aún usan valores supuestos.

**Terminado**

- Base de datos CAUCE: 27 tablas con seguridad por fila y las reglas SBS en SQL.
- Modelos 1 y 2 entrenados; cartera sintética y pronóstico cargados; API leyendo de la base.
- Web con vistas de asesor y jefe; 35 cuentas de asesores.
- Módulo de evidencias con lectura por IA.

**Riesgos**

| Riesgo                                             | Impacto                                        | Mitigación                                                   |
| -------------------------------------------------- | ---------------------------------------------- | ------------------------------------------------------------ |
| La cartera es sintética                            | Las cifras en soles son ilustrativas           | Reentrenar el modelo 2 con un extracto real de la caja       |
| El clima llega hasta 2025-12                       | El pronóstico solo cubre enero a junio de 2026 | Ingesta mensual de SENAMHI, ENFEN e INDECI                   |
| Recall de deterioro de 7 % con umbral 50 %         | Se escapan clientes que sí empeoran            | Bajar el umbral de alerta según la capacidad de los asesores |
| Saldos y garantías fijos a hoy                     | El gasto solo refleja cambios de categoría     | Proyectar amortización y desembolsos                         |
| Fotos de clientes enviadas a una API de IA externa | Requiere aprobación de la institución          | Validar con cumplimiento o usar un modelo interno            |
| Consultas a la base remota de 5 a 21 s             | Pantallas lentas                               | La API ya usa una caché de 5 minutos                         |

**Próximos pasos**

- [ ] Programar la corrida mensual: ingesta de clima, pronóstico y carga a la base, en el worker.
- [ ] Reemplazar los valores supuestos de la web (capacidad semanal, pérdida con intervención de 80 %, cortes pasados).
- [ ] Alimentar las tablas de alertas e intervenciones y mostrar las notificaciones.
- [ ] Agregar morosidad, cartera reprogramada, migración SBS y escenarios con y sin intervención.
- [ ] Mostrar la explicación del riesgo por cliente (factores principales).
- [ ] Exportar reportes a Excel y PDF.
- [ ] Decidir si el modelo climático corre dentro de la plataforma o como API externa, y actualizar la documentación: hoy los documentos dicen lo segundo y el código hace lo primero.
