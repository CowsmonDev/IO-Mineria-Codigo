# K-Means y los perfiles del agrupamiento jerárquico

## Comparación, fragmentación y estabilidad de las trayectorias académicas

Informe de resultados para revisión. Elaboración: 19 de octubre de 2026. Fecha de análisis de los datos: 1 de octubre de 2026. Población: 2.587 alumnos; diez atributos originales, incluido `deserto`.

### Propósito

Determinar qué información aporta K-Means sobre la segmentación jerárquica del estudio de Clementi y Salias. Se examinan la conservación de integrantes, las fusiones, las subdivisiones y su persistencia al repetir el ajuste o modificar la muestra. La utilidad se evalúa mediante evidencia geométrica, composición académica y sensibilidad experimental.

### Hallazgos principales

Con seis grupos, K-Means produce una síntesis muy reproducible entre semillas sobre la población completa. El ARI mínimo entre inicializaciones es 0,9942 y el Silhouette del representante es 0,4647. Sin embargo, la concordancia cae hasta 0,7198 en una de las veinte submuestras. La estabilidad frente a la inicialización y frente a la composición de la muestra son propiedades diferentes.

El grupo jerárquico J3 contiene trayectorias heterogéneas. Sus tres fragmentos principales con seis grupos reúnen 98, 74 y 51 alumnos y difieren en finales aprobados, desaprobaciones, promociones y antigüedad. Estas diferencias permiten describir heterogeneidad; la composición exacta de los fragmentos es más sensible a las submuestras que a las semillas.

### Alcance de la conclusión

Seis grupos es un candidato útil para presentar la síntesis académica. Siete grupos permite una comparación con igual cantidad de grupos; ocho ofrece mayor detalle. Ninguna configuración permite afirmar que todos sus perfiles sean robustos. El informe presenta esa diferencia y conserva DBSCAN como experiencia cerrada.

---page---

## 1. Relación con el estudio original

El informe original utiliza agrupamiento jerárquico para caracterizar trayectorias estudiantiles. En su sección de análisis de clústeres desarrolla perfiles representativos mediante cantidades de cursadas, finales, desaprobaciones, promociones, avance e inactividad. Esa lectura académica constituye la referencia conceptual de esta comparación.

La versión en inglés también propone aplicar K-Means y DBSCAN como continuidad del trabajo. La comparación actual desarrolla esa línea sobre la entrada reproducida en Python. La referencia operativa es el jerárquico actual, verificado previamente contra R, con Ward, distancia euclídea y corte a altura 35, que produce siete grupos en esta población.

Los números de grupo son etiquetas independientes. J1 en esta ejecución no debe identificarse automáticamente con el clúster 1 del PDF; K1 tampoco representa el mismo conjunto al cambiar k o la semilla. La correspondencia se establece por alumnos compartidos y por características académicas.

### Preguntas de investigación

Primera: ¿qué grupos jerárquicos mantienen concentrados a sus integrantes al aplicar K-Means? Segunda: ¿qué grupos se distribuyen entre varios destinos y qué otros orígenes reciben esos destinos? Tercera: ¿esas intersecciones presentan diferencias académicas reconocibles? Cuarta: ¿su composición se conserva ante otras inicializaciones y ante submuestras?

### Situación de DBSCAN

El informe específico documentó una región de densidad dominante y un costo elevado en ruido o fragmentación al intentar separarla. La decisión de no adoptarlo corresponde al protocolo y a las configuraciones estudiadas. Esta etapa se concentra en K-Means y mantiene esa experiencia como antecedente documentado, sin reabrir su búsqueda de parámetros.

La comparación no presupone que el jerárquico sea una clasificación verdadera ni que K-Means deba superarlo. Los desacuerdos pueden representar una reorganización informativa, una frontera poco definida o sensibilidad del procedimiento.

---page---

## 2. Población y atributos conservados

Se mantienen 2.587 alumnos y el mismo orden de filas en todos los ajustes completos. Los identificadores se utilizan para alinear resultados y no ingresan como atributos. La población conserva el filtro original de avance en finales de hasta el 50 % del plan. Por eso, las expresiones «mayor avance» y «mejor rendimiento» son relativas a esta población.

| Columna original | Interpretación | Unidad |
|---|---|---|
| tiempo_desde_ingreso | Antigüedad desde el ingreso | Días |
| cursadas_aprobadas | Cursadas aprobadas | Cantidad |
| cursadas_promocionadas | Cursadas promocionadas | Cantidad |
| cursadas_desaprobadas | Cursadas desaprobadas | Cantidad |
| materias_anotado_ult_anio | Materias con actividad de cursadas en 2023 | Cantidad |
| finales_aprobados | Finales aprobados | Cantidad |
| finales_desaprobados | Finales desaprobados | Cantidad |
| dias_dsd_ultimo_final | Tiempo desde el último final; ingreso si no hay final | Días |
| porc_finales | Finales aprobados sobre materias del plan | Proporción |
| deserto | Indicador de abandono definido por el estudio | 0 o 1 |

Los diez atributos se estandarizan con la media y el desvío muestral de la población completa, con `ddof=1`. No se retiran, ponderan ni seleccionan variables. Esa misma transformación se mantiene en las submuestras para aislar cambios de composición.

`deserto` vale 1 para 2.513 alumnos y 0 para 74. Su definición combina inactividad y estado administrativo. La actividad anual conserva la ventana histórica de 2023: la fecha de análisis de 2026 no transforma ese indicador en actividad de 2026.

Estas decisiones preservan el estudio. Las proporciones de abandono dentro de los grupos describen una entrada que ya incluye ese indicador; no constituyen validación predictiva independiente.

---page---

## 3. Cómo funciona K-Means y qué controlamos

K-Means busca k centroides que reduzcan la suma de las distancias euclídeas al cuadrado entre cada alumno y el centro de su grupo. Con centroides iniciales, asigna cada observación al centro más cercano y recalcula los centros como medias. Repite estos pasos hasta alcanzar el criterio de convergencia o el límite de iteraciones.

La función objetivo es la inercia. Como puede alcanzar soluciones locales diferentes, se prueban varios arranques. Los centros y las distancias se calculan en las diez dimensiones estandarizadas. Las figuras de perfiles expresan los valores en unidades originales para facilitar la interpretación.

| Parámetro | Valor del protocolo | Función |
|---|---|---|
| k / n_clusters | 6, 7 y 8 | Cantidad de grupos solicitados |
| init | k-means++ | Selección inicial de centros separados |
| n_init | 200 | Arranques internos; conserva el de menor inercia |
| random_state | 30 semillas prefijadas | Reproducibilidad y sensibilidad a los arranques |
| algorithm | lloyd | Alternancia entre asignación y actualización |
| max_iter | 300 | Máximo de iteraciones de cada arranque |
| tol | 0,0001 | Tolerancia de convergencia de los centros |

`n_init` no es un tamaño mínimo de grupo. K-Means no tiene un parámetro equivalente a `min_samples` de DBSCAN y puede producir grupos pequeños. Tampoco «200 inicializaciones» equivale a 200 alumnos o a 200 grupos.

La referencia previa de la aplicación se conserva en k=7, `n_init=25`, semilla 123. La validación utiliza un presupuesto común de 200 para comparar las tres cantidades de grupos sin cambiar esa referencia del programa principal.

Aumentar k reduce la inercia óptima posible por construcción; esa reducción no demuestra por sí misma que la subdivisión adicional tenga significado académico.

---page---

## 4. Criterios para leer los resultados

### Separación geométrica

Silhouette compara la proximidad de cada alumno a su propio grupo con la del grupo alternativo más cercano. Se informa sobre los 2.587 alumnos, junto con la proporción de valores negativos. Un promedio favorable puede coexistir con perfiles pequeños de fronteras poco claras. Además, esta medida favorece ciertas geometrías de agrupamiento; no establece utilidad institucional por sí sola.

### Concordancia de particiones

El índice de Rand ajustado (ARI) compara si los pares de alumnos quedan juntos o separados en dos particiones y corrige la concordancia esperada por azar. Vale 1 cuando coinciden las particiones, independientemente del número asignado a sus etiquetas. No debe leerse como porcentaje de alumnos correctamente clasificados: aquí no existen clases verdaderas conocidas.

### Persistencia de integrantes

Jaccard es la cantidad de integrantes compartidos dividida por la unión de los conjuntos. La retención es la fracción de integrantes del conjunto de referencia que permanece en el conjunto comparado. Jaccard penaliza tanto pérdidas como incorporaciones; la retención considera solamente las pérdidas respecto de la referencia.

Para comparar semillas o submuestras de una misma k se emparejan los grupos por máximo solapamiento global, uno a uno. Las intersecciones con el jerárquico heredan ese emparejamiento. No se emparejan por separado para aumentar artificialmente su estabilidad.

### Interpretación académica

Se utilizan tamaños, medias, medianas y cuartiles en unidades originales. Una separación en atributos que ya participaron del agrupamiento es descriptiva: no se presenta una prueba de significación sobre esos mismos atributos como validación independiente del descubrimiento.

Las intersecciones vacías no reciben acuerdo perfecto. Su retención es indefinida; si aparece un destino nuevo con miembros, su Jaccard puede ser cero. Se conserva la cantidad de repeticiones en las que el fragmento de referencia estuvo observado.

---page---

## 5. Diseño experimental y reproducibilidad

La exploración histórica incluyó k=5 a k=9 y permitió acotar el estudio. Esta validación ejecuta un protocolo común para k=6, 7 y 8. No suma sus ajustes a los históricos para aparentar más observaciones independientes.

| Etapa | Diseño | Ajustes |
|---|---|---:|
| Referencia previa | k=7, 25 arranques, semilla 123 | 1 |
| Inicializaciones | 3 valores de k; 30 semillas; 200 arranques | 90 |
| Submuestras | 20 muestras compartidas por las 3 k; 200 arranques | 60 |
| Control dirigido | Peor submuestra por k; 3 semillas; 1.000 arranques | 9 |

Para cada k se selecciona el ajuste completo de menor inercia entre las treinta semillas. En empates se respeta el orden declarado de semillas. La selección no utiliza el Silhouette ni la concordancia con el jerárquico. Las semillas son 123 y los enteros de 0 a 28.

La estabilidad global entre semillas usa las 435 parejas posibles por k. La estabilidad de fragmentos compara las otras 29 ejecuciones con el representante y excluye su comparación consigo mismo, que daría acuerdo perfecto automáticamente.

Las veinte submuestras contienen 2.069 alumnos cada una: la parte entera del 80 % de 2.587. Se extraen sin reemplazo dentro de cada repetición y se reutilizan las mismas posiciones para las tres k. La semilla de muestreo es 20261019; la semilla de optimización de cada submuestra es 123.

Los controles de 1.000 inicializaciones se eligieron después de identificar el ARI mínimo de cada k. Son un diagnóstico dirigido de optimización, no una nueva estimación representativa de robustez. No prueban que se haya encontrado un mínimo global.

Los archivos de protocolo registran atributos, parámetros y huellas de la matriz y del orden de identificadores. Los resultados individuales quedan en la salida de ejecución; el material del informe conserva tablas agregadas y gráficos.

---page---

## 6. Resultados globales sobre la población completa

| Método / configuración | Silhouette | ARI frente al jerárquico | Alumnos |
|---|---:|---:|---:|
| Jerárquico: Ward, altura 35 | 0,2954 | 1,0000 | 2.587 |
| K-Means previo: k=7, n_init=25, s=123 | 0,3655 | 0,6709 | 2.587 |
| K-Means: k=6, n_init=200, s=2 | 0,4647 | 0,5178 | 2.587 |
| K-Means: k=7, n_init=200, s=1 | 0,3847 | 0,6085 | 2.587 |
| K-Means: k=8, n_init=200, s=15 | 0,3666 | 0,6952 | 2.587 |

Los valores de esta tabla corresponden a los representantes elegidos por inercia. El máximo Silhouette observado entre semillas puede corresponder a otro ajuste. En particular, el intervalo de siete grupos alcanza 0,3855, aunque su representante tiene 0,3847.

| k | Inercia del representante | Grupo menor / mayor | Silhouette negativo |
|---|---:|---|---:|
| 6 | 7.402,96 | 73 / 1.390 | 3,40 % |
| 7 | 6.849,21 | 57 / 1.187 | 5,49 % |
| 8 | 6.369,10 | 73 / 1.082 | 5,72 % |

Seis grupos ofrece la mayor separación promedio de estas opciones. Ocho coincide más con el jerárquico según ARI. Esas dos observaciones responden preguntas diferentes: separación interna y semejanza con una referencia. Ninguna define automáticamente una solución preferible para el informe.

La disminución de inercia al aumentar k es esperable. Tampoco el aumento del ARI frente al jerárquico demuestra que los nuevos perfiles sean estables: las siguientes secciones examinan la composición que esos resúmenes no muestran.

No hubo ajustes exploratorios ni submuestras que alcanzaran el límite de 300 iteraciones. Converger dentro del límite confirma que el procedimiento terminó bajo su criterio; no garantiza estabilidad de la partición.

---page---

## 7. Correspondencia con siete grupos

![Figura 1. Jerárquico frente a K-Means con k=7, n_init=200 y semilla 1. Cada celda indica alumnos y porcentaje respecto del total de su fila jerárquica; el color representa ese porcentaje entre 0 y 100. Las etiquetas de los métodos son independientes. Fecha de análisis: 2026-10-01.](figures/k7_n200_correspondence.png)

J4 conserva 73 de sus 74 alumnos en K3 (98,6 %). J6 concentra 895 de 903 en K6 (99,1 %). J5 envía 313 de 355 a K5 (88,2 %) y J1 concentra 47 de 51 en K7 (92,2 %). Estos casos muestran núcleos ampliamente preservados sobre la población completa.

J3 presenta otra situación: sus 236 alumnos se distribuyen entre K1 (70), K2 (51), K4 (56), K5 (11) y K7 (48). El destino principal reúne solamente el 29,7 %. No hay una equivalencia simple entre un grupo jerárquico y un grupo K-Means.

J7 también se reorganiza: 363 de sus 636 alumnos pasan a K2 y 261 a K6. A su vez, esos destinos reciben otros orígenes. El cuadro permite observar fragmentación de filas y fusión de orígenes dentro de una misma columna.

Mantener siete grupos no preserva obligatoriamente las divisiones originales. El desacuerdo debe interpretarse mediante los atributos y su estabilidad; no equivale a un error de clasificación.

---page---

## 8. Seis grupos: síntesis y fusiones

![Figura 2. Correspondencia con k=6, n_init=200 y semilla 2. Cantidades y porcentajes dentro de cada fila jerárquica, cuyo tamaño se indica en el eje. La intensidad usa una escala explícita de 0 a 100 %. Las etiquetas son independientes. Fecha de análisis: 2026-10-01.](figures/k6_n200_correspondence.png)

J6 conserva sus 903 alumnos juntos dentro de K2 y J2 conserva sus 332 dentro de K4. Esa conservación no implica equivalencia exclusiva: K2 tiene 1.390 integrantes y K4 tiene 609. Ambos reúnen alumnos de otros orígenes jerárquicos.

En K2, J6 representa el 65,0 % y J7 aporta otros 455 alumnos. En K4, J2 representa el 54,5 %, J7 aporta 179 y J3 aporta 98. Por eso, los porcentajes por fila explican la conservación y los porcentajes por columna explican la composición de las fusiones.

J3 tiene tres destinos principales: K4 recibe 98 alumnos (41,5 %), K6 recibe 74 (31,4 %) y K1 recibe 51 (21,6 %). Los otros trece se reparten entre K5 y K2. Es una reorganización sustancial de ese grupo jerárquico.

La solución resume algunas distinciones del jerárquico mientras redistribuye otras. Puede servir como presentación sintética de trayectorias, pero la estabilidad entre semillas debe complementarse con las pruebas de composición de muestra.

---page---

## 9. Ocho grupos: mayor detalle y sus límites

![Figura 3. Correspondencia con k=8, n_init=200 y semilla 15. El porcentaje de cada celda se calcula sobre el total de su fila jerárquica, no sobre la columna ni sobre toda la población. La escala de color representa ese porcentaje. Etiquetas independientes; fecha de análisis 2026-10-01.](figures/k8_n200_correspondence.png)

Con ocho grupos, J3 se distribuye entre seis destinos. Sus mayores fragmentos son K7 (74 alumnos), K2 (71) y K3 (46); otros 45 se reparten entre K8, K4 y K6. El mayor destino reúne el 31,4 % del grupo original.

Aparecen dos conjuntos con muchas desaprobaciones pero diferente avance: K7 tiene 122 alumnos, con medias de 2,49 finales aprobados y 22,58 cursadas desaprobadas; K8 tiene 76, con 12,39 finales y 20,68 desaprobaciones. Esa distinción puede resultar descriptivamente útil y merece compararse con sus distribuciones y persistencia.

El detalle adicional tiene un costo. K2, de 73 alumnos con promociones relativamente altas, alcanza un Jaccard mínimo por perfil de aproximadamente 0,4487 entre semillas. El ARI global mínimo de 0,9686 oculta esa variación localizada.

Ocho grupos no queda validado solamente por ofrecer más perfiles ni por aproximarse más al jerárquico. Los resultados favorecen una lectura localizada: algunos conjuntos mantienen núcleos muy semejantes y otros cambian mucho al perturbar el ajuste.

---page---

## 10. Lectura académica de los seis perfiles

Los nombres siguientes son descripciones de este representante. Las cantidades de finales y cursadas son registros acumulados; las desaprobaciones no deben confundirse automáticamente con materias diferentes. Todas las medias se calculan en unidades originales.

| Grupo y tamaño | Finales aprobados | Cursadas desaprobadas | Promociones | Antigüedad, días |
|---|---:|---:|---:|---:|
| K1: 102 | 10,17 | 23,08 | 0,56 | 4.883 |
| K2: 1.390 | 0,80 | 1,67 | 0,03 | 1.686 |
| K3: 73 | 14,00 | 13,11 | 2,74 | 2.861 |
| K4: 609 | 0,69 | 9,09 | 0,09 | 4.324 |
| K5: 336 | 9,35 | 2,19 | 0,01 | 2.077 |
| K6: 77 | 5,79 | 8,87 | 2,64 | 3.137 |

K2 y K4 comparten poco avance en finales, pero se distinguen por antigüedad y desaprobaciones. K1 reúne mayor avance junto con muchas desaprobaciones y antigüedad elevada. K5 presenta mayor rendimiento relativo en finales con pocas desaprobaciones. K6 combina avance intermedio y promociones.

K3 combina el mayor avance relativo con actividad de cursadas en 2023. Sus 73 integrantes tienen `deserto=0`. Esta coincidencia debe interpretarse considerando que actividad y abandono ya están en la entrada, no como una predicción independiente conseguida por K-Means.

La estabilidad entre semillas no asegura fronteras nítidas. En K1 el Silhouette medio es aproximadamente 0,1177 y el 27,5 % de los alumnos tiene valor negativo. En K6 esos valores son 0,1276 y 24,7 %. Los resúmenes académicos pueden ser útiles aun cuando ciertos límites sean difusos, siempre que se informe esa condición.

El filtro de población impide llamar «cercanos al egreso» a estos conjuntos únicamente por comparación interna. Se mantiene la expresión «mayor avance relativo».

---page---

## 11. J3: diferencias entre sus integrantes

Los fragmentos se calculan sobre los alumnos de J3, no sobre la totalidad de cada destino K-Means. Por ejemplo, K4 tiene 609 alumnos, pero el fragmento J3/K4 solamente 98. Sus medias pueden diferir de las del destino completo.

| Fragmento | Alumnos | Finales: media | Desaprobaciones: media | Promociones: media |
|---|---:|---:|---:|---:|
| J3 / K4 | 98 | 3,09 | 12,70 | 0,41 |
| J3 / K6 | 74 | 5,80 | 8,80 | 2,69 |
| J3 / K1 | 51 | 7,65 | 25,10 | 0,53 |
| J3 / K5 | 12 | 8,67 | 2,42 | 0,00 |
| J3 / K2 | 1 | 3,00 | 17,00 | 0,00 |

Los tres fragmentos mayores reúnen 223 de los 236 alumnos, el 94,5 %. Sus diferencias aparecen también al examinar medianas y el intervalo entre los cuartiles 25 y 75 (Q1-Q3).

| Fragmento | Finales: mediana [Q1-Q3] | Desaprobaciones: mediana [Q1-Q3] | Promociones: mediana [Q1-Q3] |
|---|---|---|---|
| J3 / K4 | 3 [1-4] | 12 [6-17,75] | 0 [0-1] |
| J3 / K6 | 4,5 [3-8] | 7 [4-13] | 2 [2-3] |
| J3 / K1 | 7 [5-10] | 21 [16-29] | 0 [0-1] |

El fragmento K6 presenta más promociones y menor antigüedad: mediana de 3.103 días, frente a 4.566 en K4 y 5.203 en K1. K1 combina más finales con muchas desaprobaciones; K4 presenta menor avance. Hay solapamiento entre distribuciones, por lo que no se proponen tipos de estudiante mutuamente excluyentes fuera de este ajuste.

El fragmento de un alumno y el de doce se mantienen documentados, pero no reciben el mismo peso interpretativo que los conjuntos grandes. Las diferencias son evidencia descriptiva de heterogeneidad; su persistencia se evalúa por separado.

---page---

## 12. Distribuciones y fronteras dentro de J3

![Figura 4. Distribuciones originales de finales aprobados, cursadas desaprobadas, promociones y antigüedad dentro de J3, separadas por destino del representante k=6. Las cajas muestran mediana y cuartiles; los bigotes siguen la regla de 1,5 intervalos intercuartílicos y los puntos indican valores externos.](figures/k6_n200_fragment_distributions_j3.png)

Las promociones separan especialmente a J3/K6 de los otros dos fragmentos principales: su mediana es 2 y el intervalo intercuartílico es 2-3, mientras que K4 y K1 tienen mediana 0 e intervalo 0-1. En finales y desaprobaciones se observan diferencias acompañadas de solapamiento.

Las cajas evitan atribuir a cada alumno el promedio de su grupo. El fragmento de un solo alumno no tiene una distribución estimable; su marca solamente muestra ese registro. Los valores externos tampoco se interpretan automáticamente como errores de datos.

La separación se obtuvo utilizando estos mismos atributos junto con los otros seis. El gráfico permite comprender el resultado, pero no demuestra que existan categorías naturales o causas del abandono. Para sostener la persistencia del patrón se utilizan las repeticiones y las submuestras de las siguientes secciones.

---page---

## 13. Estabilidad frente a inicializaciones

| k | ARI mínimo entre parejas | ARI mediano | Silhouette: intervalo |
|---|---:|---:|---|
| 6 | 0,9942 | 0,9991 | 0,4645-0,4647 |
| 7 | 0,9301 | 0,9976 | 0,3763-0,3855 |
| 8 | 0,9686 | 0,9940 | 0,3647-0,3675 |

Estos ARI utilizan las 435 parejas por configuración. Las mediciones siguientes utilizan cada representante contra las otras 29 semillas, después del emparejamiento global. La diferencia de denominadores evita confundir los dos análisis.

| Configuración y fragmento de J3 | Tamaño completo | Jaccard mínimo | Jaccard mediano |
|---|---:|---:|---:|
| k=6: K4 | 98 | 0,9899 | 1,0000 |
| k=6: K6 | 74 | 0,9865 | 1,0000 |
| k=6: K1 | 51 | 0,9608 | 1,0000 |
| k=7: K2 | 51 | 0,5686 | 1,0000 |
| k=7: K4 | 56 | 0,6024 | 1,0000 |
| k=8: K2 | 71 | 0,4605 | 0,9861 |
| k=8: K6 | 11 | 0,2647 | 0,9091 |

Los tres fragmentos principales de seis grupos conservan casi todos sus integrantes entre semillas. En siete y ocho grupos aparecen alternativas con más variación localizada, incluso cuando la mediana es alta. Una mediana perfecta no elimina los casos de menor concordancia.

La tabla selecciona fragmentos relevantes para explicar el contraste; las tablas agregadas conservan todas las intersecciones. No se define un umbral universal de Jaccard para declarar aceptado un perfil. El tamaño y la distribución de las repeticiones acompañan la interpretación.

El resultado favorable de seis grupos se limita todavía a la población fija. El siguiente experimento examina otra pregunta: cuánto cambia la solución si parte de esos alumnos no participa del ajuste.

---page---

## 14. Sensibilidad a submuestras

Cada ajuste recibe 2.069 alumnos sin reemplazo. Se compara con las etiquetas del representante completo restringidas exactamente a esos mismos alumnos. No se penaliza que los restantes 518 no estén en la muestra, ni se evalúa su predicción. La estandarización sigue siendo la de la población completa.

| k | ARI mínimo | Percentil 25 | Mediana | Percentil 75 | Máximo |
|---|---:|---:|---:|---:|---:|
| 6 | 0,7198 | 0,9144 | 0,9802 | 0,9882 | 0,9929 |
| 7 | 0,7146 | 0,7905 | 0,8710 | 0,9326 | 0,9955 |
| 8 | 0,8131 | 0,9435 | 0,9762 | 0,9876 | 0,9956 |

![Figura 5. Sensibilidad de seis grupos a las veinte submuestras. Izquierda: ARI sobre los alumnos incluidos en cada repetición. Derecha: Jaccard mínimo y mediano de cada perfil completo, tras emparejamiento por solapamiento global. Estos valores no son porcentajes de acierto predictivo.](figures/k6_n200_subsample_stability.png)

Seis grupos combina una mediana elevada con algunas caídas importantes. Ocho presenta un mínimo global mayor en estas veinte repeticiones, pero eso no basta para preferir todos sus perfiles. Siete es la opción más sensible en su mediana global dentro del protocolo ensayado.

Estas muestras comparten muchos alumnos entre sí. Sus veinte resultados no constituyen veinte poblaciones independientes ni intervalos de confianza sobre todo el alumnado universitario. Tampoco se ha medido aquí la estabilidad del jerárquico al remuestrearlo: permanece como referencia fija de correspondencias.

---page---

## 15. Qué fragmentos resisten el cambio de muestra

![Figura 6. Persistencia de las intersecciones de J3 con seis grupos. Izquierda: otras 29 semillas sobre población fija. Derecha: veinte submuestras al 80 %. El tamaño n de cada etiqueta corresponde al fragmento en la población completa; los índices de submuestra se calculan solamente sobre los alumnos observados en cada repetición.](figures/k6_n200_fragment_stability_j3.png)

| Fragmento principal | Jaccard mínimo en submuestras | Jaccard mediano | Retención mediana |
|---|---:|---:|---:|
| J3 / K4, n=98 | 0,4024 | 0,8457 | 0,9220 |
| J3 / K6, n=74 | 0,1462 | 0,7817 | 0,8493 |
| J3 / K1, n=51 | 0,2241 | 0,7227 | 0,8481 |

La alta persistencia entre semillas no se traslada íntegramente al cambio de muestra. Los perfiles descriptivos de J3 son reconocibles en el ajuste completo, pero la pertenencia exacta de muchos alumnos depende de la población que participó del ajuste. No corresponde presentar sus tres fragmentos como categorías consolidadas.

En los perfiles completos de seis grupos, K3 conserva Jaccard mediano 1 y mínimo 0,9825; K5 alcanza mediana 0,9726 y mínimo 0,9345. K6 es más sensible: mediana 0,7868 y mínimo 0,0835. Los indicadores globales pueden quedar dominados por conjuntos grandes y ocultar estos comportamientos.

El fragmento J3/K2 tiene un solo integrante de referencia: aparece en quince submuestras y tiene retención mediana cero. Se informa su denominador, pero no se utiliza ese caso aislado como argumento principal sobre la estructura de J3.

---page---

## 16. Control de optimización y decisión metodológica

Se seleccionó la submuestra de menor ARI por k y se volvió a ajustar con 1.000 inicializaciones y semillas 123, 0 y 1. La tabla muestra el control de menor inercia entre esas tres semillas. Las repeticiones se numeran desde cero en los CSV.

| k | Repetición seleccionada | ARI original, 200 arranques | Semilla del control | ARI con 1.000 arranques |
|---|---:|---:|---:|---:|
| 6 | 7 | 0,7198 | 0 | 0,7205 |
| 7 | 15 | 0,7146 | 123 | 0,7159 |
| 8 | 5 | 0,8131 | 1 | 0,8178 |

Los controles mantienen una concordancia baja respecto de la referencia completa. Aumentar el esfuerzo de inicialización en esos casos no recupera la partición original. Esto debilita una explicación basada solamente en un mal arranque y respalda informar sensibilidad a la composición. El diagnóstico no prueba optimalidad global ni separa exhaustivamente todas las fuentes de variación.

| Opción | Aporte para el informe | Reserva principal |
|---|---|---|
| Seis grupos | Síntesis académica y fragmentos muy repetibles entre semillas | Algunos perfiles y fragmentos cambian al submuestrear |
| Siete grupos | Comparación con igual cantidad que el jerárquico | Variación localizada y menor mediana de concordancia en submuestras |
| Ocho grupos | Mayor detalle y mejor mínimo global en estas submuestras | Perfiles pequeños sensibles; mayor detalle no equivale a mayor robustez |

La recomendación es utilizar seis grupos como caso principal de interpretación y presentar siete y ocho como contrastes de sensibilidad. Es una elección expositiva sustentada en síntesis y evidencia, no una declaración de segmentación institucional definitiva. Las tablas completas permiten revisar esa decisión.

---page---

## 17. Conclusiones, límites y reproducción

K-Means preserva núcleos de integrantes y reorganiza otros mediante fusiones y fragmentaciones. El caso J3 muestra diferencias académicas que el resumen de un único grupo jerárquico no expresa: avance, desaprobaciones, promociones y antigüedad varían entre sus integrantes. Su interpretación requiere las intersecciones, no solamente las medias de los destinos completos.

Seis grupos ofrece una síntesis casi invariable frente a los arranques ensayados. Las submuestras añaden una limitación central: algunas pertenencias cambian mucho, y los controles de mayor inicialización no eliminan ese comportamiento. El aporte al informe es tanto la identificación de heterogeneidad como la delimitación de qué divisiones pueden sostenerse con mayor o menor confianza experimental.

No se infieren causas laborales, económicas o familiares no medidas. Tampoco se presenta predicción independiente de abandono con un indicador que ya participa en el agrupamiento. Los datos conservan sus ventanas históricas y el filtro de avance original; las conclusiones pertenecen a esta población y protocolo.

### Reproducción y evidencia

Ejecución: `python -m src.runs.kmeans_validation` mediante el entorno uv, con `OMP_NUM_THREADS=1` y `OPENBLAS_NUM_THREADS=1`. El protocolo usa la fecha 2026-10-01, k=6/7/8 y los parámetros descritos. El README del conjunto incluye los comandos completos y el renderizado del PDF.

La huella de la matriz comienza con `39ba3042df7aba74` y termina con `92c2651dd48c7`; el valor completo, las huellas de los valores originales y del orden de identificadores constan en `protocol.json`. Las tablas agregadas y las seis figuras utilizadas se regeneran junto al manuscrito con el comando del README del conjunto; no se versionan en Git. Las asignaciones por alumno permanecen en la salida de ejecución excluida de Git.

### Referencias

[1] Clementi y Salias. Informe original en español, secciones de agrupamiento jerárquico y análisis de clústeres; conservado en docs/referencias. [2] Analyzing students dropout using penalized logistic regression and hierarchical clustering: a case study in systems engineering. Versión de referencia en inglés, conclusión y trabajos futuros. [3] Experiencia con DBSCAN, informe del proyecto, octubre de 2026. [4] Scikit-learn: documentación oficial de KMeans y evaluación de clustering, scikit-learn.org/stable/modules/clustering.html. [5] Protocolo, tablas y figuras de la validación K-Means del 19 de octubre de 2026, regenerables junto a este manuscrito.
