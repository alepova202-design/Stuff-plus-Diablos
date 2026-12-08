// Manual del Stuff+ para el coach de pitcheo. Uso: node reports/build/manual.js
// Números tomados de data/processed/app/findings.json y de los entregables de la Fase 8.
// Capturas: con el dashboard corriendo, `python reports/build/capturas_dashboard.py <tmp> portada=@.scale simulador=simulador@.st-key-card_porque
//   plan=plan_casa@.rail conteo=conteo_mano@.js-plotly-plot caida=caida_stuff@.js-plotly-plot` y luego
//   `python reports/build/anotar_capturas.py <tmp> reports/figures` (recorta y numera).
const { P, H1, H2, B, figure, table, doc, save, runs, TextRun, Paragraph, AlignmentType, FONT, BLUE } = require("./common");

const ORANGE = "E8702A";
const S = { size: 21 };

// paso numerado con el mismo número naranja que aparece en las capturas
const STEP = (n, text) => new Paragraph({
  indent: { left: 460, hanging: 460 }, spacing: { after: 70, line: 264 },
  children: [new TextRun({ text: `${n}\t`, bold: true, color: ORANGE, font: FONT, size: 22 }), ...runs(text)],
  tabStops: [{ type: "left", position: 460 }],
});
// título de sección que empieza en página nueva
const H1P = (text) => new Paragraph({ heading: "Heading1", pageBreakBefore: true, spacing: { before: 0, after: 100 },
  children: [new TextRun({ text, font: FONT })] });
// semáforo con puntito de color, igual que en el dashboard
const DOT = (color, label, text) => new Paragraph({ indent: { left: 360 }, spacing: { after: 50 },
  children: [new TextRun({ text: "●  ", color, font: FONT, size: 22 }), new TextRun({ text: label, bold: true, font: FONT, size: 21 }),
    ...runs(`: ${text}`)] });
// recuadro gris para ideas que conviene recordar
const NOTE = (text) => new Paragraph({ spacing: { before: 60, after: 120, line: 264 }, indent: { left: 200, right: 200 },
  shading: { type: "clear", fill: "F3F4F6", color: "auto" },
  border: { left: { style: "single", size: 18, color: ORANGE, space: 8 } }, children: runs(text) });

const c = [
  // ------------------------------------------------------------------ portada
  new Paragraph({ spacing: { after: 20 }, children: [new TextRun({ text: "HACKATHON ISAC × DIABLOS ROJOS 2026", bold: true, size: 18, font: FONT, color: ORANGE, characterSpacing: 40 })] }),
  new Paragraph({ spacing: { after: 40 }, children: [new TextRun({ text: "Manual del Stuff+", bold: true, size: 44, font: FONT, color: BLUE })] }),
  new Paragraph({ spacing: { after: 120 }, border: { bottom: { style: "single", size: 6, color: BLUE, space: 4 } },
    children: [new TextRun({ text: "Guía para el coach de pitcheo · Equipo Cañones · Jonathan Ezequiel Quiñones Sánchez · Alejandro Poblano Vázquez", size: 19, font: FONT, color: "555555" })] }),

  P("Este manual explica qué mide el Stuff+, cómo leer sus números y cómo usar el dashboard para tomar decisiones de pitcheo en casa. No hace falta saber de modelos ni de estadística: si quieres el detalle técnico, está en el documento técnico.", S),
  P("Para abrir el dashboard, desde la carpeta del proyecto se corre .venv/Scripts/streamlit.exe run app/app.py y se abre en el navegador en http://localhost:8501. La primera vez que entras al Simulador tarda unos 15 segundos en cargar; después es inmediato.", S),

  H1("1. Qué es esto, en un minuto"),
  P("Cada lanzamiento tiene dos partes: lo que trae la bola (qué tan rápido va, cuánto se mueve, cuánto gira) y dónde la pone el pitcher. Separamos esas dos partes y les damos una calificación a cada una."),
  ...table(["Número", "Qué califica", "En corto"],
    [["**Stuff+**", "La bola: velocidad, movimiento, giro, extensión y punto de salida. No le importa dónde cayó.", "Qué tan buen motor trae el coche."],
     ["**Location+**", "Dónde la puso, según el conteo y la mano del bateador.", "Qué tan bien lo manejó el chofer."],
     ["**Pitching+**", "Las dos cosas juntas.", "Cómo le fue al coche con ese chofer."]],
    [1500, 5400, 3180], { left: true }),
  P("Las tres calificaciones salen de lo mismo: cuántas carreras le quita (o le regala) ese lanzamiento al rival, comparado con un lanzamiento promedio de la Liga Mexicana."),

  H1("2. Cómo leer un número"),
  P("Todo está en la misma escala: **100 es el promedio de la LMB**. Cada 10 puntos arriba o abajo es un escalón notable. La escala se calcula por temporada, así que un 105 de 2025 y un 105 de 2026 significan lo mismo: 5 puntos arriba del promedio de su año."),
  ...table(["Valor", "Cómo lo dice el dashboard"],
    [["120 o más", "élite"], ["110 a 119", "muy bueno"], ["103 a 109", "arriba del promedio"],
     ["98 a 102", "promedio"], ["91 a 97", "abajo del promedio"], ["90 o menos", "débil"]],
    [3000, 7080]),
  H2("El semáforo: ¿le creo al número?"),
  P("Al lado de cada número hay un punto de color. No dice si el pitcher es bueno o malo; dice si ya hay suficientes lanzamientos para confiar en la calificación."),
  DOT("2E9E5B", "Verde", "confiable. Para Pitching+ hacen falta unos 62 lanzamientos."),
  DOT("E3A21A", "Amarillo", "con cautela. Entre 27 y 62 lanzamientos: la tendencia sirve, el número exacto todavía se mueve."),
  DOT("D64545", "Rojo", "pocos datos. Menos de 27 lanzamientos: mejor no decidir nada con ese número."),
  P("El Stuff+ se estabiliza mucho más rápido que los resultados: con unos cuantos lanzamientos ya dice algo, mientras que las carreras permitidas necesitan cerca de 550 lanzamientos. Por eso es la herramienta para juzgar a un pitcher nuevo antes de que los resultados digan algo."),
  H2("Tres versiones del mismo Stuff+"),
  B("**Comparación justa** (el Stuff+ a secas): todos los pitchers calificados en el mismo aire de referencia. Sirve para comparar a uno que lanza en la CDMX con otro que lanza en la costa."),
  B("**En altitud**: el mismo lanzamiento trasladado al aire de los estadios de altitud extrema. Es lo que va a valer en casa."),
  B("**Al nivel del mar**: el mismo lanzamiento trasladado al aire de la costa. Es lo que vale de visita en un estadio bajo."),
  P("La diferencia entre las dos últimas es cuánto le cuesta (o le ayuda) la altura a ese lanzamiento."),

  H1("3. Qué le hace la altura a la bola"),
  P("El aire de la Ciudad de México es más delgado. Para la bola, eso tiene dos efectos: el aire la empuja menos, así que se mueve menos, y la frena menos, así que la bola bateada viaja más lejos. Es como lanzar en una alberca con menos agua: la bola tiene menos de dónde “agarrarse” para quebrar."),
  ...table(["Lo que encontramos", "Qué significa para el coach"],
    [["El mismo lanzamiento se mueve cerca de **24 % menos** en altitud extrema. La velocidad y el giro no cambian.", "Un pitcher no “pierde stuff” al subir: su bola es la misma, pero el aire le quita movimiento."],
     ["Una pulgada de flote vale **1.4 puntos** de Stuff+ en la altura y **2.8** al nivel del mar.", "En casa, el flote de la recta vale la mitad. No conviene pagar de más por él."],
     ["Una mph vale **1.4 puntos** en la altura y **1.3** al nivel del mar.", "La velocidad vale prácticamente lo mismo en todos lados."],
     ["La bola bateada vuela **7.6 %** más. El jonrón por elevado sube de **12.4 %** a **16.3 %**.", "El peligro en casa es el contacto elevado, no la falta de abanicadas."],
     ["Cerca de **dos tercios** de lo que pierde un pitcher en la altura viene de que la bola bateada vuela más.", "La mayor parte de la pérdida no es culpa del lanzamiento."],
     ["El cutter (**−0.7**) y el slider (**−3.0**) son los que mejor aguantan. El cambio es el que más sufre (**−7.3**).", "En casa, apoyarse en los lanzamientos que menos pierden."],
     ["La recta que flota y corre con giro eficiente es la que más pierde: **−11.4** puntos.", "La recta más cotizada a nivel del mar es la más afectada en casa."],
     ["Los bateadores compensan cerca del **40 %** del movimiento perdido.", "Los equipos de altura se acostumbran; al bajar a la costa, abanican más."]],
    [5040, 5040], { left: true, size: 19 }),

  // ------------------------------------------------------------------ módulos
  H1P("4. La portada"),
  P("Es la primera pantalla. Resume lo que aprendimos de la altura en 30 segundos y lleva a los cuatro módulos. Las pestañas de arriba sirven para moverse entre pantallas en cualquier momento."),
  ...figure("manual_portada.png", "Figura 1. Portada del dashboard.", 6.5),
  STEP(1, "**Lo que cambia en la altura.** Las cuatro cifras clave de la sección 3: el valor del flote, el de la velocidad, cuánto más vuela la bola bateada y la recta que más pierde."),
  STEP(2, "**Para el coach.** Las cinco ideas para llevarse, en una línea cada una."),
  STEP(3, "**Cómo leer los números.** La escala 100 dibujada: a la izquierda, abajo del promedio; a la derecha, élite."),
  STEP(4, "**Módulos.** Un acceso directo a cada herramienta."),

  H1P("5. Simulador"),
  P("Sirve para el trabajo de desarrollo: ¿qué pasa con el valor de este lanzamiento si gana una mph, o si le quitamos flote y le damos más movimiento lateral? Responde para la altura y para el nivel del mar al mismo tiempo."),
  ...figure("manual_simulador.png", "Figura 2. Simulador con una recta de 4 costuras típica de la liga.", 4.4),
  STEP(1, "**El lanzamiento.** Escoge el tipo y mueve la velocidad, el flote (IVB) y el lateral (HB). Al cambiar de tipo, los controles se ponen en el valor típico de la liga para ese lanzamiento."),
  STEP(2, "**¿Dónde se midió ese movimiento?** Importante: si los números vienen de un juego en casa, escoge “Altitud extrema”; si vienen de un estadio de costa, “Nivel del mar”. El simulador traslada el lanzamiento al otro aire con esa información."),
  STEP(3, "**Las tres tarjetas.** Cuánto vale en altitud extrema, cuánto a nivel del mar y la diferencia. En el ejemplo, la recta vale 98 en casa y 103 en la costa: pierde 5.1 puntos por la altura."),
  STEP(4, "**Mapa de movimiento.** El círculo blanco es el lanzamiento a nivel del mar; el negro, el mismo lanzamiento en la altura. Los puntos de fondo son lanzamientos reales de la liga del mismo tipo: en azul, el 10 % con mayor Stuff+ en altitud extrema; en rojo, el 10 % con menor. Así se ve hacia qué zona del mapa conviene mover el lanzamiento y si el perfil es común o raro. Las dos tarjetas de la izquierda dicen cuánto flote y lateral le quedan arriba."),
  STEP(5, "**Qué lo sube y qué lo baja.** Las barras azules suman puntos y las rojas restan, frente a un lanzamiento promedio de la liga. Ayuda a explicarle al pitcher por qué su lanzamiento califica así."),
  NOTE("Para trabajar con un pitcher real, abre “Cargar un lanzamiento real de un pitcher” (arriba), escoge el pitcher y el lanzamiento y presiona “Cargar en el simulador”. En “Avanzado” se pueden meter el giro, la extensión y la altura de salida; si se dejan en 0, se completan con lanzamientos reales parecidos."),

  H1P("6. Plan en casa"),
  P("Es la herramienta para preparar una serie en casa: para un pitcher concreto, en qué lanzamiento apoyarse y cuál cuidar en la altura."),
  ...figure("manual_plan.png", "Figura 3. Plan en casa de un pitcher (ID anónimo) en 2026.", 5.6),
  STEP(1, "**Escoge temporada, equipo y pitcher.** Los equipos están reconstruidos con quién juega contra quién: los datos son anónimos y no dicen cuál es Diablos. Los pitchers aparecen ordenados por número de lanzamientos."),
  STEP(2, "**Las cuatro tarjetas.** Su Stuff+ en comparación justa, su Stuff+ en altitud (con la diferencia frente al nivel del mar), su Pitching+ y su “aguante a la altura”: el percentil entre pitchers con 300 lanzamientos o más. Un percentil alto quiere decir que pierde poco al subir. Debajo, el semáforo de confianza."),
  STEP(3, "**Apóyate en / Cuida.** “Apóyate en” es su lanzamiento con mejor Stuff+ en la altura, entre los que usa al menos 5 % de las veces. “Cuida” es el que más puntos pierde en la altura, entre los que usa al menos 10 %, si pierde más de 3 puntos."),
  STEP(4, "**Stuff+ por lanzamiento.** Cada línea va del punto gris (nivel del mar) al negro (altitud extrema). Entre más larga la línea hacia la izquierda, más le cuesta la altura a ese lanzamiento. La línea punteada es el 100. Si un lanzamiento tiene pocos datos, lo dice a un lado del nombre."),
  STEP(5, "**Arsenal.** Sus lanzamientos ordenados por uso, con el color de cada tipo y el semáforo de confianza."),
  P("Más abajo hay una tabla con todo el detalle: primero lo que importa para decidir (uso, confianza, Stuff+ en altitud y al nivel del mar, diferencia) y al final la física (velocidad, flote, lateral, forma)."),

  H1P("7. Conteo y mano"),
  P("Muestra en qué parte de la zona vale más cada lanzamiento, según el conteo y la mano del bateador y del pitcher. La ubicación no depende del aire: la altitud cambia la bola, no el valor de ponerla en tal o cual lugar. Por eso este mapa sirve igual en casa y de visita."),
  ...figure("manual_conteo.png", "Figura 4. Recta de 4 costuras, conteo 0-0, pitcher y bateador derechos.", 6.5),
  STEP(1, "**Escoge el lanzamiento, el conteo y las manos.** El conteo es bolas-strikes: 3-2 son tres bolas y dos strikes."),
  STEP(2, "**El mapa.** Es la zona vista desde atrás del pitcher. El rectángulo negro es la zona de strike dividida en nueve cuadros. Azul quiere decir que ahí el lanzamiento le quita carreras al rival; rojo, que ahí es peligroso. El círculo blanco marca el mejor punto. “Adentro” siempre es hacia el cuerpo del bateador, sea derecho o zurdo."),
  STEP(3, "**Las tarjetas.** El valor del mejor punto y dónde está, y el promedio dentro y fuera de la zona. Con tres bolas, el dashboard recuerda que fallar la zona cuesta caro; con la cuenta a favor del pitcher, que tirar fuera para que persiga suele valer más que regalar un strike."),

  H1P("8. Caída del stuff (experimental)"),
  P("Muestra cómo cambian la velocidad y el flote de la recta de un pitcher conforme avanza el juego, frente a sus primeros 15 lanzamientos. Es una tendencia de toda la temporada, no una lectura en vivo."),
  ...figure("manual_caida.png", "Figura 5. Caída del stuff del mismo pitcher de la Figura 3.", 6.5),
  STEP(1, "**Por qué es experimental.** Los datos no traen el número de lanzamiento dentro del juego. Lo reconstruimos con el orden del archivo y solo usamos los juegos donde ese orden es confiable (94.5 %)."),
  STEP(2, "**Escoge temporada, equipo y pitcher.** Si un pitcher no tiene al menos 10 rectas en 3 tramos del juego, la pantalla avisa. Suele pasar con relevistas."),
  STEP(3, "**Las dos gráficas.** La línea negra es el pitcher; la banda gris, el rango normal de la liga; la línea punteada, el promedio de la liga. Un punto rojo quiere decir que en ese tramo quedó por debajo del rango normal."),
  STEP(4, "**El aviso.** Si en algún tramo la recta pierde 1 mph o más frente al inicio, aparece en rojo a partir de qué tramo. Si no, aparece en verde."),
  NOTE("Los tramos tardíos (91 lanzamientos o más) tienen pocos datos y están sesgados: solo llegan ahí los pitchers que están lanzando bien. Conviene fijarse en la tendencia de los primeros 75 lanzamientos."),

  // ------------------------------------------------------------------ uso
  H1P("9. Tres situaciones de todos los días"),
  H2("Preparar una serie en casa"),
  B("Abre **Plan en casa** con cada abridor de la serie y anota su “Apóyate en” y su “Cuida”."),
  B("Para el lanzamiento en que se va a apoyar, revisa en **Conteo y mano** dónde vale más en los conteos clave (0-0, 1-1, y con dos strikes)."),
  B("Recuerda que en casa el riesgo es la bola elevada: un lanzamiento que el bateador eleva hace más daño arriba que en la costa."),
  H2("Evaluar a un pitcher nuevo o a un prospecto"),
  B("En **Plan en casa**, mira primero su **Stuff+ de comparación justa**: es el que permite compararlo con cualquier pitcher de la liga, venga de donde venga."),
  B("Luego mira su **aguante a la altura**: un percentil alto quiere decir que su arsenal se adapta bien a casa."),
  B("Checa el semáforo. Si está en rojo, el número todavía no es confiable."),
  B("Si sus mejores lanzamientos son la recta que flota mucho o el cambio, espera que pierda más en casa. Si tiene un slider que barre o un cutter, aguantan mejor."),
  H2("Trabajo de desarrollo en el bulpen"),
  B("En el **Simulador**, carga su lanzamiento real."),
  B("Prueba cambios realistas, uno a la vez: una mph más, una pulgada más de flote, una pulgada más de lateral. Compara cuánto sube cada uno **en altitud**."),
  B("En casa, una mph rinde lo mismo que en la costa, pero una pulgada de flote rinde la mitad. Si hay que escoger en qué trabajar, la velocidad paga en todos lados."),

  H1("10. Lo que el número no dice"),
  B("**El Harp Helú no se puede aislar.** Los datos solo dicen si un estadio es de altitud extrema, media o a nivel del mar, y los IDs son anónimos. Todo lo que dice “altitud extrema” es el promedio de 6 estadios, y el Harp Helú es uno de ellos."),
  B("**Stuff+ no predice un lanzamiento suelto.** En un solo lanzamiento manda la ubicación (si cayó en la zona o no). El valor del Stuff+ aparece al juntar muchos lanzamientos: año con año se repite casi igual."),
  B("**La pérdida de la recta está subestimada.** El modelo calcula menos pérdida de la que observamos en la recta al subir. Hay que tomar esa pérdida como un mínimo: en la realidad puede ser mayor."),
  B("**Simulador y Plan en casa pueden no coincidir.** El simulador califica un lanzamiento típico; el plan en casa promedia todos los lanzamientos reales del pitcher. Pueden diferir unos puntos."),
  B("**Perfiles raros son extrapolación.** Si en el simulador se mete un lanzamiento muy distinto a lo que se ve en la LMB (fuera de la nube del mapa), el número es una suposición del modelo."),
  B("**Pocos lanzamientos, poca confianza.** El semáforo existe para eso: rojo quiere decir no decidir con ese número."),

  H1P("11. Glosario"),
  ...table(["Término", "Qué quiere decir"],
    [["Flote · IVB", "Cuánto “sube” la bola frente a una que solo cayera por la gravedad, en pulgadas. Una recta con mucho flote parece que se eleva. Negativo quiere decir que cae, como la curva."],
     ["Ride", "Otra forma de decir el flote de la recta."],
     ["Lateral · HB", "Cuánto se mueve la bola de lado, en pulgadas. Positivo es hacia el lado del brazo que lanza. Los zurdos se leen como si fueran derechos."],
     ["Giro (rpm)", "Cuántas vueltas por minuto da la bola."],
     ["Eficiencia de giro", "Qué parte del giro sirve para mover la bola. Un giro de “bala” (como el del slider corto) gira mucho pero mueve poco."],
     ["Eje de giro", "Hacia dónde gira la bola, como las manecillas de un reloj. 180° es el backspin puro de una recta."],
     ["Extensión", "Qué tan adelante suelta la bola el pitcher, en pies. Más extensión hace que la bola llegue antes al bateador."],
     ["Altitud extrema", "Los 6 estadios que los datos marcan como de altitud extrema; el Harp Helú es uno de ellos."],
     ["Comparación justa", "Calificación con todos los pitchers en el mismo aire de referencia, para comparar sin que importe dónde lanzan."],
     ["Acarreo", "Cuánto viaja la bola bateada. En la altura viaja más porque el aire la frena menos."],
     ["Conteo", "Bolas y strikes del turno, en ese orden: 2-1 son dos bolas y un strike."],
     ["Percentil", "En qué lugar queda un pitcher de 100. Percentil 75 quiere decir que está mejor que 75 de cada 100."],
     ["Recta 4 costuras (FF)", "La recta normal: la más rápida y la que más flota."],
     ["Sinker (SI)", "Recta que corre hacia el lado del brazo y se hunde."],
     ["Cutter (FC)", "Recta cortada: un poco más lenta y se mueve hacia el lado del guante."],
     ["Slider (SL) · Curva (CU)", "Rompimientos. El slider es más rápido y barre de lado; la curva es más lenta y cae."],
     ["Cambio (CH) · Splitter (FS)", "Lanzamientos lentos que parecen recta. El cambio corre y cae; el splitter se hunde."]],
    [2400, 7680], { left: true, size: 19 }),
];

save(doc(c, "Manual del Stuff+"), "manual_stuff_plus.docx");
