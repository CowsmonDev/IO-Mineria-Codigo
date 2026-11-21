# Comparación de agrupamientos de estudiantes mediante clustering jerárquico, K-Means y DBSCAN

**Trabajo final de Investigación Operativa — Facultad de Ciencias Exactas, UNICEN**

Autor: Agustin Tomas Crespo. Profesor: Gustavo Illescas.

> Borrador actualizado el 19 de noviembre de 2026. La comparación usa la fecha de análisis `2025-08-26`.

## 1. Antecedentes y pregunta de investigación

Clementi y Salias estudiaron la deserción en Ingeniería de Sistemas mediante datos académicos del SIU Guaraní, regresión logística penalizada LASSO y clustering jerárquico. El jerárquico permitió describir perfiles a partir del avance académico, permanencia, actividad y deserción.

En trabajos futuros propusieron aplicar K-Means y DBSCAN para contrastar la estabilidad de los perfiles hallados. Esta extensión retoma esa comparación sobre la misma base académica.

La pregunta es: **¿cómo cambia la agrupación de los mismos estudiantes al aplicar K-Means y DBSCAN sobre los mismos atributos usados por el jerárquico?**

## 2. Objetivo y alcance

### Objetivo general

Comparar cómo cambia la agrupación de los mismos estudiantes al aplicar K-Means y DBSCAN sobre la misma entrada académica utilizada por el clustering jerárquico, analizando la cantidad de grupos, sus integrantes y sus características académicas.

### Objetivos específicos

1. Establecer una entrada común reproducible y verificar la equivalencia del jerárquico en R y Python.
2. Obtener asignaciones independientes mediante los tres métodos.
3. Comparar cantidad, tamaños, cobertura y separación de los grupos.
4. Analizar qué alumnos permanecen juntos y qué perfiles se dividen, se fusionan o aparecen como ruido.
5. Examinar la sensibilidad de K-Means a la inicialización y a la composición de la muestra.

Los nuevos métodos se aplican a los atributos, no a los clusters producidos por el jerárquico. La referencia jerárquica permite estudiar diferencias; sus etiquetas no se consideran verdaderas clases.

Se conserva LASSO como antecedente separado. Sus coeficientes no seleccionan ni ponderan atributos del clustering. El enriquecimiento socioeconómico, la predicción supervisada y la aplicación institucional de alertas quedan fuera del alcance.

## 3. Entrada común

### Población y preparación

Se utilizan cuatro CSV de estudiantes, regularidades, historia académica y materias de planes. El procesamiento selecciona Ingeniería de Sistemas, con fecha de inscripción posterior a `2011-01-01` y anterior a `2023-12-31`, excluye egresados y un alumno de intercambio, aplica los filtros originales y conserva la población con `porc_finales <= 0.5`. Por ese filtro, «mayor avance» significa siempre avance relativo dentro de esta población: ningún grupo está compuesto por alumnos cercanos al egreso en sentido estricto.

La entrada contiene 2.587 alumnos. `prepare_input` conserva sus identificadores por separado y construye dos tablas alineadas por posición: valores originales y valores estandarizados.

### Atributos

El orden de las diez columnas es el siguiente. Todas se almacenan como `float64` después de la preparación.

| Atributo | Significado en la implementación | Unidad original |
|---|---|---|
| `tiempo_desde_ingreso` | Tiempo entre inscripción y fecha de análisis. | Días |
| `cursadas_aprobadas` | Cursadas aprobadas según los registros y ajustes por cambio de plan del original. | Conteo |
| `cursadas_promocionadas` | Cursadas aprobadas con condición de promoción. | Conteo |
| `cursadas_desaprobadas` | Registros reprobados o ausentes, con ajustes por cambio de plan del original. | Conteo |
| `materias_anotado_ult_anio` | Materias distintas registradas en regularidades de 2023. | Conteo |
| `finales_aprobados` | Registros de finales aprobados. | Conteo |
| `finales_desaprobados` | Registros de finales reprobados o ausentes. | Conteo |
| `dias_dsd_ultimo_final` | Tiempo desde el último final; sin finales, desde la inscripción. | Días |
| `porc_finales` | Finales aprobados divididos por la cantidad de materias del plan según los filtros originales. | Proporción |
| `deserto` | Condición de deserción calculada por el procesamiento original. | 0 o 1 |

Cada columna se estandariza restando su media y dividiendo por su desvío muestral (`ddof=1`). Los identificadores y las etiquetas de agrupamiento no integran la matriz. `deserto` sí la integra, como en el código original; por ello su distribución por grupo es descriptiva y no constituye validación independiente de predicción de abandono.

### Fecha de análisis

Dos atributos de tiempo y la deserción dependen de la fecha de cálculo, mientras que la actividad anual quedó fija en 2023. `deserto` vale 1 si pasaron más de 730 días desde el último final y no hay materias registradas en 2023, o si la calidad administrativa es «Abandono». Al correr la fecha hacia adelante, cada vez más alumnos superan los 730 días sin que la ventana de actividad avance.

La comparación se realiza con `2025-08-26`, fecha en la que la deserción afecta a 1.579 alumnos (61,0 %). Esa fecha forma parte de la [verificación R–Python](../resultados/verificacion-fechas-r-python.md), con ARI=1 entre ambas implementaciones. Los tres métodos reciben la misma entrada, de modo que las diferencias observadas entre agrupamientos se deben al método y no a la preparación de los datos.

## 4. Métodos

El output principal es una etiqueta por alumno. A partir de esa asignación se calculan cantidades, medias y distribuciones por grupo en unidades originales.

| Método | Criterio de agrupamiento | Cantidad de grupos | Configuración |
|---|---|---|---|
| Jerárquico | Distancias euclídeas, enlace Ward y corte del árbol. | El corte h=35 produce siete. | Igual al estudio original. |
| K-Means | Centros que minimizan la suma de distancias euclídeas al cuadrado (inercia). | Se fija k; se estudian k=6, 7 y 8. | k-means++, 200 inicializaciones, 30 semillas, Lloyd, 300 iteraciones, tolerancia 0,0001. |
| DBSCAN | Regiones conectadas por densidad. | Surge de los parámetros; puede dejar ruido. | `eps=1,5`, `min_samples=5` (incluye al propio punto). |

Para cada k se ejecutaron treinta semillas prefijadas (123 y 0 a 28) y se eligió como representante el ajuste de menor inercia. Esa elección no usa Silhouette ni la coincidencia con el jerárquico. Los grupos se numeran independientemente en cada método y en cada k: K1 no equivale a J1, y K1 con k=6 no es el mismo conjunto que K1 con k=7.

## 5. Cómo se comparan los agrupamientos

- **Correspondencia de integrantes.** Tablas cruzadas con los grupos jerárquicos en filas y los de K-Means en columnas. Cada celda indica alumnos y porcentaje dentro de la fila jerárquica. Una fila concentrada en una columna indica conservación; una fila repartida indica fragmentación; una columna que recibe varias filas indica fusión.
- **Perfiles.** Medias, medianas y cuartiles en unidades originales de cada grupo y de cada intersección relevante.
- **Concordancia global.** ARI (índice de Rand ajustado): 1 si las particiones coinciden, cercano a 0 si coinciden como al azar. No es un porcentaje de aciertos, porque no existen clases verdaderas.
- **Separación.** Silhouette por alumno y por grupo, sobre toda la población.
- **Estabilidad de K-Means.** Ante la inicialización (ARI entre las 435 parejas de semillas) y ante la composición de la muestra (20 submuestras del 80 %, comparadas con el representante sobre los mismos alumnos). La persistencia de cada grupo se mide con Jaccard, intersección sobre unión, tras emparejar grupos por máximo solapamiento.

## 6. Resultados

### 6.1 Grupos del clustering jerárquico

El jerárquico forma siete grupos. J1, J4 y J7 corresponden a los clusters 1, 4 y 7 que Clementi y Salias describen en la sección 4.3 de su informe; los cuatro restantes no se desarrollan allí y se describen a partir de esta ejecución:

| Grupo | Alumnos | Lectura académica | Antigüedad, años | Cursadas aprob. / desaprob. | Finales aprobados | Deserción | Silhouette medio |
|---|---:|---|---:|---|---:|---:|---:|
| J1 | 98 | Rezagados con muchas desaprobaciones (cluster 1 del PDF) | 11,9 | 17,8 / 22,3 | 10,4 | 94 % | 0,09 |
| J2 | 410 | Ingreso antiguo sin avance: casi sin finales e inactivos desde hace más de 10 años | 11,9 | 2,7 / 10,3 | 1,0 | 100 % | 0,34 |
| J3 | 179 | Trayectoria intermedia con algunas promociones, sin actividad reciente | 7,6 | 6,1 / 7,4 | 4,1 | 100 % | 0,00 |
| J4 | 79 | Mayor avance relativo, con promociones y actividad en 2023 (cluster 4 del PDF) | 6,8 | 23,7 / 12,7 | 13,8 | 11 % | 0,15 |
| J5 | 676 | Ingresantes recientes con poco avance y algún final en los últimos dos años | 3,3 | 2,3 / 1,1 | 1,9 | 0 % | 0,50 |
| J6 | 889 | Abandono temprano: casi sin cursadas ni finales aprobados | 4,6 | 0,4 / 3,0 | 0,1 | 100 % | 0,52 |
| J7 | 256 | Progreso regular en finales, pocas desaprobaciones (cluster 7 del PDF) | 3,9 | 10,1 / 1,9 | 10,1 | 0 % | 0,37 |

Los grupos grandes (J5, J6) están bien separados. J1 y J4, los perfiles más informativos del PDF, tienen fronteras difusas (Silhouette 0,09 y 0,15). J3 tiene Silhouette medio prácticamente nulo y el 52 % de sus alumnos con valor negativo: en promedio están más cerca de otro grupo que del propio.

### 6.2 Grupos que forma K-Means

Se probaron tres cantidades de grupos con K-Means. La tabla resume cada una:

| Cantidad de grupos (k) | Silhouette | Concordancia con el jerárquico (ARI) | Estabilidad ante la semilla (ARI mínimo) | Estabilidad ante submuestras (ARI mínimo / mediana) |
|---:|---:|---:|---:|---|
| 6 | 0,420 | 0,755 | 1,000 | 0,959 / 0,987 |
| 7 | 0,432 | 0,780 | 0,995 | 0,898 / 0,939 |
| 8 | 0,431 | 0,772 | 0,963 | 0,913 / 0,955 |

- **Silhouette:** qué tan separados están los grupos, de −1 a 1; más alto es mejor. Como referencia, el jerárquico obtiene 0,407.
- **Concordancia con el jerárquico:** cuánto se parecen los integrantes de los grupos de K-Means a los de los siete grupos jerárquicos (1 sería la misma partición).
- **Estabilidad ante la semilla:** la menor concordancia entre las treinta ejecuciones con semillas distintas; 1 significa que todas dan la misma partición.
- **Estabilidad ante submuestras:** concordancia al repetir el ajuste con veinte submuestras del 80 % de los alumnos.

Para cada k se informa la ejecución de menor inercia entre las treinta semillas: semilla 123 para k=6, 6 para k=7 y 23 para k=8.

Las tres soluciones separan algo mejor que el jerárquico y concuerdan bastante con él. Son prácticamente insensibles a la inicialización: con k=6, las treinta semillas producen exactamente la misma partición. Frente al cambio de muestra, k=6 es la más estable. Se toma k=6 como solución principal y k=7, con igual cantidad de grupos que el jerárquico, como contraste.

Perfiles de K-Means con k=6:

| Grupo | Alumnos | Lectura académica | Antigüedad, años | Cursadas aprob. / desaprob. | Finales aprobados | Promociones | Deserción | Silhouette medio |
|---|---:|---|---:|---|---:|---:|---:|---:|
| K1 | 851 | Abandono temprano | 4,1 | 0,7 / 2,6 | 0,3 | 0,12 | 100 % | 0,53 |
| K2 | 588 | Ingreso antiguo sin avance | 11,0 | 2,4 / 9,8 | 1,0 | 0,16 | 100 % | 0,27 |
| K3 | 135 | Rezagados con muchas desaprobaciones | 11,2 | 18,3 / 18,8 | 10,7 | 1,11 | 93 % | 0,09 |
| K4 | 64 | Mayor avance relativo y actividad en 2023 | 6,6 | 24,8 / 12,8 | 14,3 | 3,20 | 2 % | 0,27 |
| K5 | 663 | Ingresantes recientes activos con poco avance | 3,2 | 2,2 / 1,0 | 1,8 | 0,00 | 0 % | 0,52 |
| K6 | 286 | Progreso regular en finales | 4,3 | 10,0 / 2,0 | 10,0 | 0,02 | 5 % | 0,33 |

En las veinte submuestras, el Jaccard mediano de cada grupo está entre 0,971 y 1,000. El grupo menos estable es K3 (mínimo 0,812), que es también el de frontera más difusa (Silhouette 0,09; 32 % de valores negativos).

### 6.3 Correspondencia con el jerárquico

![Correspondencia entre el jerárquico y K-Means con k=6. Filas: grupos jerárquicos con su tamaño. Columnas: grupos de K-Means. Cada celda muestra alumnos y porcentaje sobre el total de la fila jerárquica; el color codifica ese porcentaje en una escala de 0 a 100 %. Las etiquetas de ambos métodos son independientes. K-Means k=6, n_init=200, semilla 123; fecha de análisis 2025-08-26.](../resultados/figuras/kmeans/correspondencias-k6-2025-08-26.png)

El porcentaje de cada celda usa como denominador el tamaño de la fila jerárquica, no el de la columna ni el de toda la población.

**Perfiles conservados.** Seis de los siete grupos jerárquicos mantienen la mayoría de sus integrantes juntos:

- J7 (regulares, cluster 7 del PDF) → K6: 246 de 256 (96,1 %).
- J5 (ingresantes activos) → K5: 653 de 676 (96,6 %).
- J2 (ingreso antiguo sin avance) → K2: 389 de 410 (94,9 %).
- J1 (rezagados, cluster 1 del PDF) → K3: 86 de 98 (87,8 %).
- J6 (abandono temprano) → K1: 776 de 889 (87,3 %).
- J4 (mayor avance, cluster 4 del PDF) → K4: 64 de 79 (81,0 %).

Los tres perfiles que el PDF desarrolla persisten con otro algoritmo y los mismos atributos. Sus medias en K-Means son casi idénticas a las publicadas:

| Perfil del PDF | Jerárquico | K-Means k=6 | Diferencia principal |
|---|---|---|---|
| Cluster 1, rezagados | J1: 98 alumnos; 17,8 aprob.; 22,3 desaprob.; 94 % deserción | K3: 135 alumnos; 18,3 aprob.; 18,8 desaprob.; 93 % deserción | K-Means incorpora alumnos con avance comparable desde J2, J3 y J4. |
| Cluster 4, mayor avance | J4: 79 alumnos; 23,7 aprob.; 3,3 promociones; 11 % deserción | K4: 64 alumnos; 24,8 aprob.; 3,2 promociones; 2 % deserción | K-Means retira a los miembros inactivos de J4. |
| Cluster 7, regulares | J7: 256 alumnos; 10,1 aprob.; 1,9 desaprob.; 0 % deserción | K6: 286 alumnos; 10,0 aprob.; 2,0 desaprob.; 5 % deserción | K-Means suma 23 alumnos de J5 y 13 de J3 con avance similar. |

**Los ajustes de frontera tienen sentido académico.** Los 12 alumnos de J4 que K-Means envía a K3 tienen deserción del 67 % y su último final fue hace 3,7 años en promedio, frente a 1,5 años en K4. K-Means separa del perfil «avanzado» a quienes tienen buen avance pero dejaron de rendir, y los agrupa con los rezagados. Por eso K4 tiene casi toda su población activa (deserción 2 %), mientras que J4 mezclaba ambos casos (11 %). De modo análogo, 11 alumnos de J1 con 33,6 cursadas desaprobadas pero sólo 5,5 aprobadas pasan al grupo de ingreso antiguo sin avance (K2). Por último, 113 alumnos de J6 con mayor antigüedad (8,4 años frente a 4,0) pasan también a K2: la frontera entre abandono temprano y abandono sin avance a largo plazo depende de la antigüedad.

**Fragmentación de J3.** J3 es el único grupo que K-Means no conserva. Sus 179 alumnos se reparten entre cuatro destinos según su nivel de avance y antigüedad:

| Intersección | Alumnos | Antigüedad, años | Cursadas aprobadas | Finales aprobados (mediana) | Cursadas desaprobadas | Promociones | Destino |
|---|---:|---:|---:|---:|---:|---:|---|
| J3 ∩ K1 | 73 | 5,2 | 3,7 | 2 | 6,6 | 1,4 | Abandono temprano |
| J3 ∩ K2 | 75 | 9,7 | 5,4 | 3 | 8,5 | 1,2 | Ingreso antiguo sin avance |
| J3 ∩ K3 | 18 | 9,0 | 16,2 | 9 | 11,2 | 2,1 | Rezagados |
| J3 ∩ K6 | 13 | 7,0 | 9,8 | 9 | 1,1 | 0,4 | Progreso regular |

Todos sus integrantes tienen `deserto=1`. Lo que el jerárquico reunió parece ser un conjunto de alumnos con algunas promociones y avance intermedio, más que un perfil diferenciado: K-Means los asigna al perfil vecino que mejor describe su avance y su antigüedad. Esto coincide con el Silhouette casi nulo de J3. Las intersecciones son estables entre semillas (Jaccard 1) y, en submuestras, conservan medianas entre 0,86 y 0,99.

### 6.4 Siete y ocho grupos

![Correspondencia entre el jerárquico y K-Means con k=7. Misma lectura que la figura anterior: alumnos y porcentaje dentro de cada fila jerárquica, color proporcional a ese porcentaje entre 0 y 100 %, etiquetas independientes. K-Means k=7, n_init=200, semilla 6; fecha de análisis 2025-08-26.](../resultados/figuras/kmeans/correspondencias-k7-2025-08-26.png)

Con k=7 se repiten los seis perfiles anteriores y aparece un séptimo grupo, K1 (84 alumnos), formado por 65 alumnos de J3 junto con 10 de J4, 6 de J1 y 3 de J2. Es el núcleo de J3 con promociones: 2,55 promociones, 9,6 cursadas aprobadas, 5,9 finales y 96 % de deserción. Igualar la cantidad de grupos del jerárquico hace reaparecer un equivalente parcial de J3. Sin embargo, ese grupo es el menos estable: su Jaccard mediano en submuestras es 0,42 y su Silhouette medio 0,11. El grupo de rezagados también pierde estabilidad (mediana 0,79). Por eso la concordancia en submuestras baja de 0,987 con k=6 a 0,939 con k=7.

Con k=8, K-Means divide además el ingreso antiguo sin avance según la cantidad de desaprobaciones. Separa 142 alumnos con 21,2 cursadas desaprobadas y 5,2 aprobadas (mediana en submuestras 0,77). El grupo intermedio con promociones vuelve a aparecer y vuelve a ser inestable (mediana 0,42).

Para la submuestra de menor concordancia de cada k se repitió el ajuste con 1.000 inicializaciones. El ARI prácticamente no cambió (k=6: 0,959; k=7: 0,899; k=8: 0,906). La variación se debe a qué alumnos participan del ajuste, no a una mala optimización.

### 6.5 DBSCAN

DBSCAN se exploró por separado ([informe de DBSCAN](../resultados/experiencia-dbscan.pdf)) y se descartó: con las configuraciones probadas forma pocos grupos grandes con ruido o muchos grupos pequeños, y no aporta una segmentación de perfiles útil. Por eso no se compara con el jerárquico.

## 7. Reproducción

```bash
uv run python main.py --date 2025-08-26 --output output/comparison-2025-08-26
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 uv run python -m src.runs.kmeans_validation \
  --date 2025-08-26 \
  --output output/k-means/validation-2025-08-26 \
  --deliverables output/k-means/validation-2025-08-26/bundle \
  --repeats 20 --fraction 0.8
cp output/k-means/validation-2025-08-26/k6_n200/plots/correspondence.png docs/resultados/figuras/kmeans/correspondencias-k6-2025-08-26.png
cp output/k-means/validation-2025-08-26/k7_n200/plots/correspondence.png docs/resultados/figuras/kmeans/correspondencias-k7-2025-08-26.png
```

El primer comando ejecuta los tres métodos de referencia y los casos fijos de DBSCAN. El segundo ejecuta la exploración de K-Means con k=6, 7 y 8, las submuestras y los controles. Los resultados y las figuras se regeneran a partir de los CSV originales y no se versionan en Git. El manuscrito de [validación de K-Means](../resultados/kmeans-validation/report.es.md) documenta el mismo protocolo con la fecha `2026-10-01`.

## 8. Discusión y conclusiones

**Los perfiles del estudio original se sostienen.** Con la misma entrada, K-Means reproduce los tres perfiles que Clementi y Salias desarrollaron (rezagados, mayor avance relativo y progreso regular) con medias casi idénticas, y conserva también los perfiles de abandono temprano, ingreso antiguo sin avance e ingresantes recientes. La concordancia global (ARI entre 0,76 y 0,78) no refleja una segmentación distinta, sino una misma estructura con fronteras ajustadas.

**K-Means corrige fronteras y disuelve un grupo.** Las diferencias se concentran en tres puntos. El perfil de mayor avance pierde a quienes dejaron de rendir y queda formado casi exclusivamente por alumnos activos. El perfil de rezagados recibe alumnos de avance comparable desde otros grupos. J3 no se sostiene como grupo: sus integrantes se reparten entre los perfiles vecinos según su avance y antigüedad. Cuando se fuerzan siete u ocho grupos, aparece un grupo intermedio con promociones, pero su composición cambia mucho al variar la muestra.

**Cantidad de grupos.** Seis grupos es la síntesis más robusta para estos datos: la misma partición con cualquier semilla, concordancia mínima de 0,96 en submuestras y todos los perfiles con Jaccard mediano superior a 0,97. Siete grupos separa algo mejor en promedio (Silhouette 0,432 frente a 0,420), pero su grupo adicional no es estable. J3 no parece representar un perfil distinto de los otros seis.

**DBSCAN.** Se exploró y se descartó porque no produce una segmentación de perfiles que justifique compararla con el jerárquico.

**Límites.** `deserto` integra la entrada, por lo que su proporción por grupo describe la composición y no constituye una predicción independiente. Además, depende de la fecha de análisis (sección 3). Las conclusiones se refieren a esta población, con avance en finales de hasta el 50 %, y a sus diez atributos académicos. No se infieren causas socioeconómicas no medidas. Las veinte submuestras comparten muchos alumnos entre sí y no equivalen a poblaciones independientes.

## 9. Fuentes

- Clementi, G. y Salias, L. G. (2025). [Informe de Trabajo Final de Investigación Operativa](IO-Mineria-Informe-Clementi-Salias.pdf), secciones 3.2, 4.3 y 5.
- [Analyzing students dropout using penalized logistic regression and hierarchical clustering: a case study in systems engineering](<Analyzing students dropout using penalized logistic regression and hierarchical clustering a case study in systems engineering.docx.pdf>), secciones 3, 4.4 y 5.
- [Código original R](../../Legacy/scripts) y [preparación actual](../../src/data/preparation.py).
- [Verificación R–Python](../resultados/verificacion-fechas-r-python.md), [informe de DBSCAN](../resultados/experiencia-dbscan.pdf) y [registro de K-Means](../resultados/experiencia-kmeans.md).
- [Documentación de clustering de scikit-learn](https://scikit-learn.org/stable/modules/clustering.html).
