## Para quién es esta guía

Esta guía es para el Usuario avanzado y el Administrador, quienes preparan la calculadora para los demás. Todo valor que usa un cálculo se puede cambiar: las listas de hilos, bastidores, máquinas y bobinas, y cada ajuste en Configuración y listas. El Creador y el Lector ven los mismos valores, solo para leer, y el precio del cono queda oculto para ellos.

Los métodos siguen la práctica publicada del bordado y se revisaron contra estudios publicados. Cada valor predeterminado es un punto de partida: cámbielo para que coincida con sus máquinas, sus hilos y su taller.

## ¿Llegamos a la fecha?

La aplicación abre en Respuesta rápida. Escriba las puntadas de un logo, sus colores, la cantidad de la orden y las cabezas que puede correr, y luego presione para cuándo es o elija una fecha. Todo lo demás sale de Configuración y listas, como en la pestaña Calcular; el ritmo de una cabeza es el de la primera máquina de la lista, o el de la de 21 cabezas de la muestra.

La línea bajo el número grande dice sí o no para sus cabezas: las horas de máquina de la orden en ellas (la fila de Cabezas comparadas de la pestaña Calcular) contra las horas de máquina de hoy a la fecha. El número grande son las cabezas, y las personas, que llegarían a la fecha; los recuadros dan piezas por turno por cabeza y por semana en sus cabezas. Ver cómo se calcula muestra los ajustes y cada paso; Abrir el planeador completo abre la pestaña Calcular con esta orden.

```simple-example
Puntadas por logo: 7340
Colores: 1
Cantidad de la orden (piezas): 2100
Cabezas que puede correr (1 a 24): 12
Máquina (la de la muestra): Máquina 4
¿Para cuándo es?: En 1 semana
=> Cabezas para llegar a la fecha: 8 cabezas de este tipo y 2 personas
=> Piezas por turno, por cabeza: 48.0
=> Piezas por semana, sus cabezas: 3,312.0
=> La orden toma, con 12 cabezas: 29.17 horas de máquina
=> Horas de máquina hasta la fecha de entrega: 46.00 h
```

## Empiece con la orden de muestra

En la pestaña Calcular también, la primera visita abre una orden de muestra, basada en un estudio textil publicado sobre bordado en una máquina de 21 cabezas, con la guía paso a paso encendida. La nota al inicio de la respuesta dice de dónde viene la orden de muestra. Cambie cualquier valor, o presione Empezar mi propia orden, y la orden es suya: una nota al pie de la respuesta dice entonces que el sistema se adapta a sus requisitos y a las condiciones de su taller, debajo de los números que quizá aún no coinciden con su taller. Cargar la orden de muestra la trae de vuelta, y Deshacer sigue a cada borrado durante cinco segundos.

La línea de guía sobre los campos nombra el siguiente campo por llenar. Apáguela con el interruptor de la guía paso a paso; la página guarda su elección en esta computadora.

## Escriba una orden

Los campos siguen el orden en que una orden llega al piso. Primero el logo, del archivo del diseño: puntadas, colores, cortes de hilo, logos por pieza y el hilo. Luego la orden: cuántas piezas y, si la hay, la fecha de entrega. Luego el piso: la máquina (su velocidad aparece a un lado, de la lista de máquinas), las cabezas que atiende un operador, y cómo se embasta y se respalda la pieza.

Solo se necesitan tres campos: las puntadas de un logo, los colores y la cantidad de la orden. Los demás campos son opcionales. Déjelos vacíos y el cálculo usa su valor predeterminado: sin cortes de hilo, un logo por pieza, una pieza por bastidor, una capa de entretela, y el primer bastidor, hilo, máquina y bobina de las listas. El resultado nombra cada campo que tomó un valor predeterminado en Llenado con valores predeterminados, con el valor que tomó, para que nunca se confunda con un valor escrito.

La respuesta se actualiza mientras escribe, y nada se guarda hasta que presiona Guardar resultado. Un resultado guardado conserva su nombre, la hora y la versión de ajustes que usó. La pestaña recuerda la última orden que guardó, así una orden repetida empieza desde ahí.

Para contar conos por color, agregue una fila por color con sus puntadas y su hilo. Puede pegar filas copiadas de una hoja de cálculo: ponga el cursor en el primer campo de una fila y pegue, y las filas se llenan desde ahí. Enter en la última fila agrega una nueva. Cada color se redondea hacia arriba a conos enteros por su cuenta, y la página avisa cuando las filas no suman las puntadas o no coinciden con el número de colores.

## Lea un archivo DST

Leer un archivo DST, en la parte del logo de la orden, llena las puntadas, los colores y los cortes con un archivo de diseño Tajima DST. Las puntadas son las que cose la máquina; los saltos y los paros de color no se cuentan. Tres o más saltos seguidos después de una puntada cuentan como un corte (el valor predeterminado del lector de archivos). El ancho y el alto del diseño aparecen junto al archivo; ninguna fórmula los usa.

Los registros de un archivo DST no traen colores de hilo, sino los paros donde la máquina cambia de color. Los colores cuentan los bloques de puntadas entre paros, así que un diseño que regresa a un color ya usado cuenta ese bloque otra vez: compárelo con la hoja de corrida.

Un campo llenado dice "del archivo"; si lo cambia, dice "escrito sobre el 3 del archivo", con el número del archivo, y el resultado y las exportaciones lo marcan igual. El cálculo sigue lo que tiene el campo. La aplicación lee el archivo en memoria y no guarda el archivo; su nombre, su tamaño y sus números se guardan con el resultado. La X junto al archivo deja de usarlo y conserva sus números como valores escritos.

## Estime desde una imagen

Sin archivo de diseño, Estimar desde una imagen lee una imagen JPEG o PNG del logo. Escriba su ancho o su alto en la prenda; el otro lado sigue las proporciones del logo. El fondo (transparente, o el color de la orilla) queda fuera, y también el margen alrededor del logo: la medida que escribe es la del logo, no la de la imagen. Lo demás se agrupa en 12 regiones de color como máximo; una franja de color demasiado delgada para coser, como la orilla mezclada que un programa de dibujo deja alrededor de una forma, se une a la región que más toca. La aplicación lee la imagen en esta computadora y guarda su nombre y sus números, no la imagen.

El ancho promedio del trazo de cada región es 2 × área ÷ contorno: hasta 1 mm una línea corrida, hasta 10 mm una columna de satín, más ancha un relleno. Cerca de cada uno de esos dos límites la cuenta pasa poco a poco de un tipo al otro, en una franja del 50% del límite a cada lado (0.5 a 1.5 mm, luego 5 a 15 mm), así que un cambio pequeño de medida nunca salta una región de una cuenta a la otra. Un relleno se cuenta por su área, una columna de satín o una línea por su largo (la mitad de su contorno), cada uno con una densidad baja y una alta, así que la respuesta es un rango (la alta del satín sube sobre las cifras publicadas por el refuerzo que una imagen no muestra). Su punto medio llena las puntadas y las regiones llenan los colores, marcados "de la imagen". Cambie el tipo de una región en la tabla, o escriba sobre cualquiera de los dos números. Es un estimado: un contorno trazado en píxeles sale hasta una cuarta parte más largo en las curvas.

```picture-example
Ancho del logo (mm): 70
Ancho del logo en la imagen (píxeles): 140
Región 1: 6,000 píxeles, 320 bordes
Región 2: 800 píxeles, 180 bordes
Región 3: 180 píxeles, 184 bordes
=> Región 1: relleno, 1,650 a 4,650
=> Región 2: satín, 198 a 405
=> Región 3: línea corrida a satín, 48% satín, 121 a 237
=> Todo el logo: 1,969 a 5,292, punto medio 3,631
```

## Lea la respuesta

La respuesta se lee como un supervisor planea una orden: el ritmo, luego el tiempo, luego las personas.

El ritmo va primero: piezas por hora de una cabeza, el número grande, y luego por turno. La tabla debajo da los mismos dos para las cabezas de un operador juntas y para todo el trabajo, todas las cabezas de la máquina. Un turno es de 8 horas salvo que un Usuario avanzado cambie Duración del turno. Un resultado guardado antes de que existiera Duración del turno dice "no registrado" en su turno y en cada cifra por turno.

Tiempo para terminar da las horas de máquina de la orden, sus turnos y sus semanas. Con fecha de entrega, una línea dice si la orden alcanza, con las horas de sobra o las que faltan, y la siguiente da las cabezas y personas que la terminarían a tiempo (Fecha de entrega, abajo). La barra mide la orden contra las horas de máquina hasta la fecha de entrega, y se pone ámbar solo por las horas que faltan; sin fecha de entrega la mide contra una semana, solo como referencia. El texto bajo la barra dice cuál.

Personas y cabezas da las personas que necesita la máquina, personas enteras, junto a sus cabezas, luego qué limita el ritmo y cuánto espera una cabeza a su operador (Operadores y personas, abajo). La capacidad se expresa en piezas; cada reducción es un ajuste con nombre, aplicado una sola vez, nunca una pila de porcentajes.

Materiales a comprar está junto a la respuesta: conos de hilo de aguja, bobinas, y entretela y cubridor en hojas o rollos. Cada uno muestra primero el número entero a comprar y debajo la cifra exacta. El Usuario avanzado y el Administrador también ven el costo del hilo.

Ver el cálculo abre el cálculo detrás de cada número. Cada resultado es una fórmula con nombre y cada grupo entre paréntesis, y luego la misma fórmula con los números de esta corrida, para que cualquiera la rehaga a mano. Cada resultado se muestra con los decimales que usa la respuesta, redondeado hacia arriba desde la mitad, así que el cálculo termina en el mismo número de la respuesta; una línea de números escribe sus valores con los decimales de más que pida rehacerla a mano.

Bajo la respuesta, el cálculo, la tabla completa de Resultados, las cabezas comparadas y la Configuración usada empiezan plegados, para que la respuesta vaya primero. Las tablas siguen un solo orden, el mismo en el PDF, el XLSX y el CSV: las filas de Resultados (ritmo, tiempo para terminar, personas, el ciclo del logo, luego los materiales y el costo), las cabezas comparadas, la configuración usada y al final los avisos. El cálculo se abre con Ver cómo se calculó, o con Ver el cálculo; los demás se abren con Mostrar, y cada uno se cierra con Ocultar. La Configuración usada se abre sola cuando un ajuste se cambió solo para esta corrida, y su encabezado dice cuántos ajustes están estimados hasta verificarse, así que se ve aunque esté plegada. Las entradas que tomaron un valor predeterminado, el archivo o la imagen del logo y cada aviso siempre se muestran.

La tabla Cabezas comparadas muestra la misma orden desde 1 cabeza: minutos por pieza, piezas por hora y por semana, las horas de máquina y semanas que toma la orden, y los operadores que necesitan esas cabezas. Llega hasta las cabezas de la máquina elegida, así que su última fila es el resultado de arriba; escriba un número de 1 a 24 en Cabezas comparadas, hasta, para ver más o menos filas.

La verificación de la bobina muestra cuántas puntadas dura una bobina. Cuando el cambio de bobina está activado, el tiempo de máquina cuenta un cambio cada vez que una bobina se acaba, así que los dos números son iguales. Si sabe cuánto duran sus bobinas, escríbalo en Puntadas que dura una bobina: el tiempo de máquina usa entonces su número, y el resultado lo marca como escrito. Los avisos van al final, cada uno nombra el campo al que se refiere.

```example
Cantidad de la orden (piezas): 1500
Puntadas por logo: 10000
Colores: 5
Cortes de hilo: 6
Logos por pieza: 1
Piezas por bastidor: 1
Capas de entretela: 1
Bastidor: Bastidor 1
Máquina: Máquina 2
Bobina: Tipo L
=> Hilo de aguja: Hilo de bordado 1 (Color 1, tex 27), longitud, Por pieza: 78.74 yd
=> Conos a comprar, Por orden: 22 conos
=> Hilo de bobina (Tipo L), bobinas a comprar, Por orden: 450 piezas
=> Entretela, hojas a comprar, Por orden: 1575 piezas
=> Ciclo (Máquina 2, 6 cabezas), Por periodo: 13.67 min
=> Minutos de máquina, Por orden: 3,416.7 min
=> Piezas por semana, Por periodo: 1,211.7 piezas
```

## Operadores y personas

Una cabeza hace una pieza no más rápido de lo que la máquina la borda o el operador la atiende, lo que sea más lento. El operador dedica el tiempo de manejo a cada pieza: embastar, cargar, descargar, cortar hilos, revisar y doblar. Un operador atiende varias cabezas, así que cada cabeza recibe una pieza nueva cada tiempo de manejo × cabezas por operador; ese es el lado operador. El lado máquina es el ciclo, más el manejo en una cabeza sencilla embastada en la máquina, que se detiene mientras se maneja. El lado más lento fija el ritmo, y el resultado dice cuál, junto con las personas que necesita la máquina (personas enteras, con la parte exacta del tiempo de un operador) y las piezas que hace un operador por semana.

Las cabezas por operador se fijan para cada orden en Cabezas por operador; vacío, toma el ajuste. El tiempo de manejo viene como estimado: tómelo en su propio piso y fíjelo en Configuración y listas, o apague el modelo de operador para ver la máquina sola. Una cabeza más lenta para el operador no cuesta producción mientras el operador fija el ritmo. Cada fila de Cabezas comparadas conserva el embastado de la máquina elegida.

Un logo chico en una máquina de una cabeza, con los 2.5 minutos de manejo y las 4 cabezas por operador predeterminados: la cabeza borda en 2.7 minutos, pero el operador la atiende cada 10.

```example
Cantidad de la orden (piezas): 1000
Puntadas por logo: 2000
Colores: 3
Máquina: Máquina 1
=> Ciclo (Máquina 1, 1 cabeza), Por periodo: 2.73 min
=> Minutos por cabeza por pieza (limitado por el operador), Por pieza: 10.000 min
=> Minutos de máquina, Por orden: 10,000.0 min
=> Piezas por turno, por cabeza, Por periodo: 48.0 piezas
=> Piezas por turno, por operador, Por periodo: 192.0 piezas
=> Espera de la cabeza por pieza, Por pieza: 4.77 min
=> Piezas por operador por semana, Por periodo: 1,104.0 piezas
```

Aquí la cabeza borda 5.23 minutos, con el manejo incluido, y luego espera 4.77 a su operador. Con menos cabezas en la máquina de las que atiende un operador, se toma que el operador atiende las demás en otras máquinas: una cabeza a 4 cabezas por operador recibe la cuarta parte de un operador, y el resultado aún muestra una persona entera.

## Tome el tiempo de su propio manejo

Los 2.5 minutos de manejo son un estimado; su piso tiene su propio número. Tómelo en una orden normal, con los operadores que suelen correrla. Arranque el cronómetro cuando el operador toma una prenda y párelo cuando esa prenda está doblada y fuera de la máquina: embastar, cargar, descargar, cortar hilos, revisar y doblar cuentan. El tiempo de costura no cuenta, ni los descansos ni la espera de trabajo. Tome suficientes piezas, entre operadores y turnos, para que el promedio deje de moverse; quite una pieza que salió mal y promedie el resto. Tome cada tipo de prenda por separado, porque una gorra se maneja distinto que una camisa, y fije el promedio en Configuración y listas.

## Elija las cabezas por operador

Empiece con cuántas cabezas atiende hoy una persona en su piso. Luego lea la respuesta. Si cada cabeza espera a su operador, el operador marca el ritmo: menos cabezas por operador acortan la espera y suben lo que hace cada cabeza, a cambio de más personas. Si las cabezas no esperan, la máquina marca el ritmo y al operador le sobra tiempo: más cabezas por operador usan ese tiempo. Lo que hace el operador por turno no cambia mientras él es el límite, así que la decisión es personas contra cabezas.

## Fecha de entrega

Escriba una fecha de entrega y la aplicación cuenta los días de hoy a esa fecha. A las horas de máquina por semana que ya usa la capacidad, esos días dan las horas de máquina que quedan: días ÷ 7 × horas por semana. La orden alcanza cuando sus horas de máquina no pasan de esas; la respuesta da las horas de sobra, o cuántas faltan. También da las cabezas del tipo de esta máquina que terminarían a tiempo, minutos por cabeza por pieza × cantidad ÷ (horas que quedan × 60), redondeado hacia arriba, y las personas que necesitan a sus cabezas por operador. Esas cabezas pueden estar en más de una máquina.

El logo chico otra vez, con entrega en 14 días: 92 horas de máquina contra las 166.67 que toma.

```example
Cantidad de la orden (piezas): 1000
Puntadas por logo: 2000
Colores: 3
Máquina: Máquina 1
Fecha de entrega (opcional): en 14 días
=> Horas de sobra (faltan si es menor que 0), Por orden: -74.67 h
=> Cabezas para terminar a la fecha, Por orden: 2 cabezas
=> Personas para terminar a la fecha, Por orden: 1 persona
```

## Todo valor que puede cambiar

Los ajustes de hilo son el hilo de aguja por puntada, el hilo de bobina por puntada, el tex del hilo de bobina y su desperdicio, la unidad que usa la lista de materiales para las bobinas y el precio del cono. Cada hilo de la lista lleva su propio tex, desperdicio y largo del cono.

Los ajustes de entretela son la forma de suministro, hoja o rollo, con el tamaño de la hoja o el ancho y largo del rollo, el margen de corte alrededor del bastidor, el desperdicio, el gramaje cuando quiere gramos, y la regla de dos capas con su límite de puntadas. El cubridor tiene los mismos ajustes propios.

Los ajustes de tiempo de máquina son los segundos de un cambio de color, un corte de hilo y un cambio de bastidor, y tres eventos que puede activar: un cambio de bobina cada vez que una bobina se acaba, una rotura de hilo cada cierto número de puntadas, y un cambio de cono. Cada máquina de la lista tiene sus cabezas, de 1 a 24, y su velocidad en puntadas por minuto, hasta 2,000.

Los ajustes de operador son el modelo de operador, encendido o apagado; el tiempo de manejo por pieza; las cabezas que atiende un operador, el valor predeterminado de Cabezas por operador; y dónde se embasta una cabeza sencilla, en la máquina o en bastidores de repuesto. Una máquina de varias cabezas se toma como embastada en bastidores de repuesto mientras borda, así que solo se detiene para el cambio de bastidor. Otro taller fija aquí su propio tiempo de manejo y sus cabezas por operador.

La capacidad usa las horas de máquina por semana. Vacío, es el máximo legal semanal del año del plan; un Usuario avanzado puede poner un número menor, como 40. El año del plan también es un ajuste, y también la duración del turno que usan el ritmo por turno y los turnos para la orden; la capacidad sigue por semana.

Los ajustes de la imagen son las densidades baja y alta de un relleno (puntadas por cm²), una columna de satín y una línea corrida (puntadas por cm), la línea corrida y la columna de satín más anchas, y la mezcla alrededor de cada límite de ancho (0 para un salto directo). Un resultado los muestra solo cuando su logo vino de una imagen.

El Usuario avanzado y el Administrador también pueden cambiar cualquier ajuste para una sola corrida, en Configuración solo para este cálculo. Los ajustes guardados quedan como están, y el resultado dice qué ajustes cambió esa corrida.

## Versiones de ajustes y notas de cambio

Guardar ajustes o listas escribe una versión nueva con su nombre, la hora y una nota de cambio opcional. Nada se sobrescribe. La lista de versiones en Configuración y listas muestra quién cambió qué y cuándo, con cada nota de cambio; las notas quedan en ese historial y no se muestran en la pantalla de la orden.

Un valor que rompe una regla, como horas de máquina por semana arriba del máximo legal del año del plan, se rechaza nombrando el campo. Cada ajuste muestra su fuente y si todavía es una estimación.

## Resultados guardados

Cada resultado guardado queda como estaba: nunca se edita ni se borra. La pestaña Resultados guardados los lista con quién corrió cada uno, cuándo, la versión de ajustes, la cantidad y las puntadas. Elija una fila para abrirlo, con su respuesta, sus cuentas y sus archivos.

Un resultado conserva los ajustes y las listas con que se corrió. Cambiar un ajuste después no cambia un resultado viejo; corra la orden otra vez para tener uno nuevo con los ajustes de hoy.

## Exportaciones y el archivo de entrega

Cada resultado guardado se exporta como PDF, XLSX o CSV, en inglés o español, en las unidades que muestra la página. El PDF es un reporte, en el mismo orden que la respuesta en la pantalla. Su portada nombra el producto al que pertenecen los números: el **Producto o estilo** y la **Descripción** escritos en La orden, ambos opcionales. Si se dejan vacíos, la portada dice que la orden no nombra producto, y lo mismo dicen la respuesta, el CSV y el resumen del XLSX; un producto nombrado también sigue al nombre del resultado en el pie de cada sección y encabeza su hoja. Luego la portada da una línea por respuesta, Ritmo, Tiempo para terminar, Personas y cabezas, Logo y orden, Materiales y Costo, cada una con liga a su sección. Cada sección se sostiene sola, así que puede imprimirse o enviarse por separado: la pregunta que responde, las condiciones que usó (con los valores predeterminados y los estimados marcados), la respuesta y una gráfica. El cálculo detrás de cada número sigue a las secciones, y las tablas completas van al final. El XLSX tiene las mismas secciones, una hoja cada una, y luego una hoja Cálculo con cada fórmula viva sobre celdas con nombre; la hoja Entradas tiene los valores de los que parten, así que cambiar uno ahí recalcula todas las secciones, con sus frases y su gráfica. Cada fórmula guarda también su valor calculado, así que una vista previa que no calcula muestra igual los números. Las filas de costo aparecen solo para el Usuario avanzado y el Administrador.

El archivo de entrega es un archivo JSON para otra aplicación, como una de planeación o de costos. Elija Consumo para BOM o Planeación de capacidad como su propósito. Lleva la orden, las cantidades en unidades fijas (libras, conos, bobinas, hojas y minutos de máquina) y la versión de ajustes, y nunca una tarifa ni un costo. El formato del archivo está en el README del repositorio.

## Unidades, idioma y pantalla

El interruptor de unidades muestra los largos en yardas y pulgadas o en metros y centímetros. Solo cambia cómo se muestran los números; el cálculo es el mismo. EN y ES cambian el idioma de la página, y el idioma de exportación lo sigue salvo que elija otro.

Oscuro cambia entre claro y oscuro, y Animación apaga o enciende los pequeños movimientos de la página.

## Cuentas y roles

El uso individual no pide iniciar sesión: quien abre la aplicación es Administrador. En uso individual la aplicación solo escucha en esta computadora.

Un Administrador puede cambiar a uso en equipo en la pestaña Cuentas. Entonces cada persona inicia sesión y tiene un rol. El Lector abre resultados. El Creador además corre cálculos. El Usuario avanzado además cambia ajustes y listas y ve tarifas y costos. El Administrador además administra personas y el modo.

Cambiar a uso en equipo crea la primera cuenta de Administrador cuando no hay ninguna. Las contraseñas necesitan al menos 10 caracteres. Después de cinco contraseñas equivocadas, el inicio de sesión espera 15 minutos. Cambiar el rol de una persona o desactivarla cierra su sesión. El último Administrador activo no se puede quitar.
