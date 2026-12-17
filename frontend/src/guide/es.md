## Calcular un trabajo

La pestaña Calcular convierte una orden de bordado en hilo, bobina, entretela y tiempo de máquina. Escribe las puntadas de un logo, sus colores y cortes de hilo, cuántos logos lleva una pieza, cuántas piezas caben en un bastidor y la cantidad de la orden. Elige de las listas el bastidor, las capas de entretela, el hilo de aguja, la máquina y la bobina. Marca Cubridor cuando el diseño necesita una película encima.

Calcular y guardar guarda el resultado con tu nombre, la hora y la versión de la configuración que usó, y la página lo muestra a la derecha. La pestaña recuerda el último trabajo que calculaste, así que una orden repetida empieza desde ahí. Si falta un valor o está fuera de rango, la página nombra el campo y no se guarda nada.

Para contar conos por color, agrega una fila por color con sus puntadas y su hilo. Cada fila se redondea a conos enteros por su cuenta. La página avisa cuando las filas no suman las puntadas o no coinciden con el número de colores.

## Leer un resultado

Un resultado tiene dos partes. El consumo para la lista de materiales da el hilo de aguja en largo, libras y gramos, y luego los conos: la cifra exacta y los conos enteros a comprar. El hilo de bobina viene igual, en bobinas. La entretela y el cubridor dan el tamaño de corte y luego las hojas o el largo de rollo, exactos y a comprar.

La planeación de capacidad da el ciclo de un bastidor: el tiempo de costura a la velocidad de la máquina más los cambios de color, los cortes de hilo y el cambio de bastidor. Los minutos de máquina por pieza dividen el ciclo entre las cabezas y las piezas por bastidor. Las piezas por semana usan el ajuste de horas de máquina por semana; si está vacío, aplica el máximo legal semanal del año del plan. La tabla Cabezas comparadas, debajo de los resultados, muestra la misma orden desde 1 cabeza: minutos por pieza, piezas por hora y por semana, y las horas de máquina y semanas que toma la orden. Llega hasta las cabezas de la máquina elegida, así que su última fila es el resultado de arriba; para ver más o menos filas, escribe un número de 1 a 24 en Cabezas comparadas, hasta.

La verificación de la bobina muestra cuántas puntadas dura una bobina. Con el evento de cambio de bobina activo, el tiempo de máquina cuenta un cambio cada vez que una bobina se termina, así que ambos números son iguales. Los avisos quedan debajo de las tablas, cada uno con su fila.

```example
Cantidad de la orden (piezas): 1500
Puntadas por logo: 10000
Colores: 5
Cortes de hilo: 6
Logos por pieza: 1
Piezas por bastidor: 1
Capas de entretela: 1
Bastidor: Hoop 1
Máquina: Machine 2
Bobina: Type L
=> Hilo de aguja: Thread item 1 (Color 1, tex 27), longitud, Por pieza: 78.74 yd
=> Conos a comprar, Por orden: 22 conos
=> Hilo de bobina (Type L), bobinas a comprar, Por orden: 450 piezas
=> Entretela, hojas a comprar, Por orden: 1575 piezas
=> Ciclo (Machine 2, 6 cabezas), Por pieza: 13.667 min
=> Minutos de máquina, Por orden: 3,416.7 min
=> Piezas por semana, Por pieza: 1,211.7 piezas
```

La misma orden en una máquina de una cabeza conserva el ciclo y necesita seis veces los minutos de máquina.

```example
Cantidad de la orden (piezas): 1500
Puntadas por logo: 10000
Colores: 5
Cortes de hilo: 6
Logos por pieza: 1
Piezas por bastidor: 1
Capas de entretela: 1
Bastidor: Hoop 1
Máquina: Machine 1
Bobina: Type L
=> Ciclo (Machine 1, 1 cabeza), Por pieza: 13.667 min
=> Minutos de máquina, Por orden: 20,500.0 min
=> Piezas por hora de máquina, Por pieza: 4.39 piezas
```

## Resultados guardados

Cada cálculo se guarda, y un resultado guardado nunca se edita ni se borra. La pestaña Resultados guardados los lista con quién calculó cada uno, cuándo, la versión de la configuración, la cantidad y las puntadas. Elige una fila para abrirla en la pestaña Calcular.

Un resultado conserva la configuración y las listas con que se calculó. Cambiar un ajuste después no cambia un resultado viejo; vuelve a calcular el trabajo para tener uno nuevo con la configuración de hoy. La tabla Configuración usada de cada resultado marca cada valor distinto del inicial, cada valor estimado hasta que alguien lo verifique y cada valor cambiado solo para ese cálculo.

PowerUser y Admin pueden cambiar ajustes para un solo cálculo, en Configuración solo para este cálculo. La configuración guardada no cambia, y el resultado dice qué ajustes cambió ese cálculo. Creador y Lector no pueden.

## Configuración y listas

La pestaña Configuración y listas guarda cada valor que usa un cálculo: hilo por puntada, desperdicio de bobina, tamaños de entretela y cubridor, tiempos de máquina y capacidad. Cada ajuste muestra su valor inicial, su fuente (inicial, capturado, tabla, medido, asignado, derivado o estimado) y si todavía es estimado.

Solo PowerUser y Admin cambian la configuración y las listas. Creador y Lector ven los mismos valores, solo para leer. Las tarifas y costos, como el precio del cono, se muestran solo a PowerUser y Admin; los cálculos de los demás los usan igual.

Guardar escribe una nueva versión de la configuración con tu nombre, la hora y una nota opcional. Nada se sobrescribe, y la lista de versiones muestra quién cambió qué y cuándo. Un valor que rompe una regla, como horas de máquina por semana arriba del máximo legal del año del plan, se rechaza y se nombra el campo.

Las listas guardan los hilos de bordado, los bastidores, las máquinas y las bobinas. Una máquina tiene de 1 a 24 cabezas. Cada hilo lleva su propio tex, desperdicio y largo del cono. El hilo de bordado tiene su propia lista y nunca se mezcla con el hilo de costura.

## Exportaciones y archivo de entrega

Cada resultado se exporta en CSV, XLSX o PDF, en inglés o español, en las unidades que muestra la página. La exportación trae las mismas filas que la página, la configuración usada y los avisos. Las filas de costo aparecen solo para PowerUser y Admin.

El archivo de entrega es un archivo JSON para otra aplicación, como una de planeación o de costos. Elige Consumo para BOM o Planeación de capacidad como su propósito. Lleva la orden, las cantidades en unidades fijas (libras, conos, bobinas, hojas y minutos de máquina) y la versión de la configuración, y nunca una tarifa ni un costo. El formato del archivo está en el README del repositorio.

## Unidades e idioma

El selector Unidades muestra los largos en yardas y pulgadas o en metros y centímetros. Solo cambia cómo se muestran los números; el cálculo es el mismo. El selector EN y ES cambia el idioma de la página, y el idioma de la exportación lo sigue salvo que elijas otro.

El botón de tema cambia entre claro y oscuro.

## Cuentas y roles

El uso individual no pide iniciar sesión: quien abre la aplicación es Admin. En uso individual la aplicación solo escucha en esta computadora.

Un Admin puede cambiar a uso en equipo en la pestaña Cuentas. Entonces cada quien inicia sesión y tiene un rol. Lector abre resultados. Creador además hace cálculos. PowerUser además cambia la configuración y las listas y ve tarifas y costos. Admin además administra personas y el modo.

Cambiar a uso en equipo crea la primera cuenta Admin cuando no hay ninguna. Las contraseñas necesitan al menos 10 caracteres. Después de cinco contraseñas equivocadas, el inicio de sesión espera 15 minutos. Cambiar el rol de una persona o desactivarla cierra su sesión. No se puede quitar al último Admin activo.
