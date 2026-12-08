// Guion de la entrevista de 10 minutos (Fase 8). Uso: node reports/build/guion.js
const { P, H1, H2, B, table, doc, save, TextRun, Paragraph, FONT, BLUE } = require("./common");

const c = [
  new Paragraph({ spacing: { after: 40 }, children: [new TextRun({ text: "Guion de la entrevista (10 minutos)", bold: true, size: 34, font: FONT, color: BLUE })] }),
  new Paragraph({ spacing: { after: 120 }, border: { bottom: { style: "single", size: 6, color: BLUE, space: 4 } },
    children: [new TextRun({ text: "Equipo Cañones · Jonathan Ezequiel Quiñones Sánchez · Alejandro Poblano Vázquez", size: 19, font: FONT, color: "555555" })] }),
  P("**Antes de empezar:** abrir el dashboard (streamlit run app/app.py) y entrar una vez al *Simulador* para que cargue el motor (~15 s). Tener abierto el documento técnico en la Figura 3 (calibración) y el one-pager."),

  ...table(["Minuto", "Qué decir", "Qué mostrar"],
    [["0:00–1:00", "La pregunta: ¿qué tan buena es cada bola y cuánto cambia en el aire de la CDMX? Usuario: el coach de pitcheo. Tukey: mejor una respuesta aproximada a la pregunta correcta.", "Portada del dashboard"],
     ["1:00–2:30", "Los datos no traían estadio: lo reconstruimos con quién juega con quién (pureza 100 %). Medimos la densidad del aire con el frenado de la recta: 0.78–0.83 en altitud extrema, lo que predice la física.", "Figura 1 (índice de aire)"],
     ["2:30–4:00", "Tres termómetros (Stuff+, Location+, Pitching+) sobre carreras evitadas. Truco clave: trasladamos el mismo lanzamiento a otro aire. Validamos en 4 exámenes; el más duro: sin ver ningún estadio de altura, acertamos igual. Y está calibrado: lo que predice es lo que pasa (pendiente 0.98 en Stuff+ y 1.05 en Pitching+).", "Tabla 1 / Figura 3"],
     ["4:00–6:30", "Demo: recta de 95 mph y 19″ de ride (pierde mucho) vs cutter (casi no pierde); en el mapa, azul el 10 % más efectivo en altitud y rojo el 10 % menos. Plan en casa de pitcher_00595: su slider vale 109 en casa y lo usa solo 13 %, su recta cae a 97. Mapa de zona por conteo.", "Simulador → Plan en casa → Conteo y mano"],
     ["6:30–8:30", "Hallazgos: el ride vale la mitad y la velocidad igual; slider (109) y cutter (105) son el mejor arsenal en altitud y ganan Stuff+ relativo; dos tercios de la pérdida es la bola bateada que vuela más; el bateador compensa ~40 %.", "Tablas 3–4, Figuras 4 y 6"],
     ["8:30–10:00", "Qué cambiaría: (1) a quién contratar: Tabla 5, por ejemplo pitcher_00626 (118 en altitud, casi no pierde); (2) qué lanzamientos usar en casa: pitcher_00338 usa 28 % un cambio que cae a 92; (3) dónde lanzar por conteo. Límites: 6 estadios, recta subestimada. Cierre.", "Tabla 5 y one-pager"]],
    [1300, 6000, 2780], { left: true, caption: "Tiempos aproximados; dejar 1 minuto de margen para preguntas." }),

  H1("Preguntas difíciles y cómo contestarlas"),
  H2("¿Por qué no aíslan el Harp Helú?"),
  P("Los datos solo traen la categoría de altitud y los IDs son anónimos. Reconstruimos los 20 estadios, pero no podemos ponerles nombre sin información externa; por honestidad reportamos los 6 de altitud extrema. Con la lista de estadios se afina en minutos."),
  H2("Stuff+ explica 0.3 % por lanzamiento: ¿no es malo?"),
  P("Por lanzamiento domina la ubicación (si cae en la zona o no); la física sola explica poco de un pitch suelto. Pero el índice ordena y está calibrado: el 10 % más alto de Stuff+ gana 1.63 carreras por cada 100 lanzamientos y el 10 % más bajo pierde 1.59, con pendiente 0.98 (Figura 3). Y al promediar es muy estable: r = 0.91 año a año, y predice el valor del año siguiente casi como el resultado real (0.31 vs 0.36)."),
  H2("¿Cómo saben que el índice de aire es física y no calibración del Trackman?"),
  P("Para el mismo pitcher, velocidad, extensión y altura de salida casi no cambian entre estadios, pero el arrastre sí; el índice es estable entre temporadas (0.015), coincide con la atmósfera estándar a 2,240 m (≈0.80) y, al corregir por él, la eficiencia de giro queda casi igual entre entornos."),
  H2("¿Por qué no usaron los 24 estados base-out?"),
  P("No hay corredores en base en los datos. Estimamos pesos de la LMB con las carreras hasta el final de la media entrada; los comparamos con una regresión (que salía comprimida) y con valores de referencia, y quedaron plausibles (jonrón 1.49, sencillo 0.49, ponche −0.36)."),
  H2("¿Hay fuga de información?"),
  P("Las features de arsenal usan solo física de la misma temporada, nunca resultados; cada lanzamiento se califica con un modelo que nunca vio a su pitcher; los hiperparámetros se eligieron solo con el examen por pitcher, y los exámenes por temporada y estadio solo se reportan."),
  H2("El delta de la recta está subestimado: ¿por qué confiar?"),
  P("Lo mostramos nosotros: el modelo acierta la dirección y el orden por tipo y queda dentro del intervalo salvo en la recta (−0.30 vs −0.78). Es un piso: en la altura la recta pierde al menos eso; probablemente se suman cambios de uso, ubicación y la adaptación del bateador."),
  H2("¿Por qué k = 9 si la silueta prefería 4?"),
  P("Hopkins = 0.93 confirma que hay grupos. Con k = 4 solo salen las familias que ya conocemos (recta, slider, curva, cambio); k = 9 es el máximo local de la meseta 8–10 y separa formas dentro de cada familia, que es justo lo que importa en la altura (−11.4 vs −1.0 entre dos rectas)."),
  H2("¿Por qué Stuff+ se estabiliza con ~2 lanzamientos y en FanGraphs con ~80?"),
  P("Medimos cosas distintas: nosotros, qué tan consistente es la predicción física dentro de un tipo de lanzamiento; FanGraphs, su relación con resultados. Ambos dicen lo mismo en la práctica: la física se conoce rápido y los resultados tardan."),
  H2("¿Cómo lo usaría el coach el día del juego?"),
  P("Antes de la serie, *Plan en casa* para decidir en qué lanzamientos apoyarse; durante el juego, el mapa de *Conteo y mano*; entre series, el *Simulador* para trabajar la forma. La caída del *stuff* es experimental y la presentamos como tendencia, no en vivo."),
  H2("¿Cómo elegirían a un agente libre?"),
  P("Con la Tabla 5: pitchers de otros estadios ordenados por su Stuff+ en altitud, mirando su aguante y su arsenal. El mejor en altitud (pitcher_01078, 119) pierde −6.2 al subir; pitcher_00626 vale casi lo mismo (118) y solo pierde −0.9 con recta, slider y cutter. La lista completa de 2024–2026 va en los scores."),
  H2("¿Y la confidencialidad?"),
  P("Todo corre en local; los datos no se suben a ningún servicio ni se versionan; los IDs anónimos no se intentan reidentificar y nada se usa para apuestas."),
];

save(doc(c, "Guion de la entrevista"), "guion_entrevista.docx");
