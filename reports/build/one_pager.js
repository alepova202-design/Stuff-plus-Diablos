// One-pager de recomendaciones (Fase 8). Uso: node reports/build/one_pager.js
const { P, H2, B, doc, save, runs, TextRun, Paragraph, AlignmentType, FONT, BLUE } = require("./common");

const S = { size: 20 };
const b = (t) => B(t);
const c = [
  new Paragraph({ spacing: { after: 40 }, children: [new TextRun({ text: "Cómo ganar con el pitcheo en la altura", bold: true, size: 34, font: FONT, color: BLUE })] }),
  new Paragraph({ spacing: { after: 20 },
    children: [new TextRun({ text: "Recomendaciones para el director deportivo y el coach de pitcheo · ISAC × Diablos Rojos 2026", size: 19, font: FONT, color: "555555" })] }),
  new Paragraph({ spacing: { after: 120 }, border: { bottom: { style: "single", size: 6, color: BLUE, space: 4 } },
    children: [new TextRun({ text: "Equipo Cañones · Jonathan Ezequiel Quiñones Sánchez · Alejandro Poblano Vázquez", size: 19, font: FONT, color: "555555" })] }),

  P("**En una frase:** en el aire delgado la bola se mueve ~24 % menos y la bateada vuela ~8 % más; el *ride* de la recta vale la mitad, la velocidad vale lo mismo y el slider que barre es el lanzamiento que mejor conserva su valor.", S),

  H2("Para el director deportivo: a quién contratar y desarrollar"),
  b("**Velocidad primero.** Cada mph vale lo mismo en la altura que a nivel del mar (1.4 puntos de Stuff+)."),
  b("**No pagues de más por el ride.** Una pulgada de flote vale 2.8 puntos a nivel del mar y solo 1.4 en la altura. La recta de mucho *ride* con giro eficiente, la más cotizada, es la que más pierde (−11 puntos)."),
  b("**Busca un slider que barra** (mucho movimiento lateral, 6–8 mph menos que la recta): conserva su valor en la altura. El cutter casi no cambia."),
  b("**El arsenal que más rinde en casa** se apoya en slider y cutter: en altitud extrema el slider califica 109 y el cutter 105, contra 97 del cambio. El 10 % de pitchers con mejor Stuff+ en la altura usa el cambio solo el 4 % de las veces (12 % el promedio)."),
  b("**Cuidado con los perfiles de cambio** como arma principal: es el lanzamiento que más pierde (−7 puntos); si lo tienen, que se hunda."),
  b("**Para un agente libre,** ordena a los pitchers de otros estadios por su Stuff+ en altitud y revisa su aguante: pitcher_00626 vale 118 en altitud y casi no pierde al subir (−0.9). La lista está en la Tabla 5 del documento técnico y en los scores entregados."),
  b("**Evalúa prospectos con Stuff+, no con carreras permitidas.** Stuff+ es confiable con muy pocos lanzamientos y predice el año siguiente casi como los resultados, que necesitan ~550 lanzamientos para estabilizarse."),

  H2("Para el coach: cómo usar a los pitchers en casa"),
  b("**Apóyate en los lanzamientos que menos pierden** (slider, cutter, rectas de *ride* medio). El módulo *Plan en casa* dice, por pitcher, en cuál apoyarse y cuál cuidar."),
  b("**El riesgo en casa es el contacto elevado, no la falta de abanicadas:** los jonrones por elevado suben de 12.4 % a 16.3 % y cerca de dos tercios de lo que pierde un pitcher en la altura viene de la bola bateada."),
  b("**Los bateadores se ajustan** a la altura (compensan ~40 % del movimiento perdido); los equipos de altura abanican más cuando bajan al nivel del mar: ventaja para sus pitchers de visita."),
  b("**Ubicación por conteo:** el módulo *Conteo y mano* muestra dónde vale más cada lanzamiento según el conteo y la mano del bateador; la ubicación no depende del aire."),
  b("**Entre series:** usa el *Simulador* para ver qué cambio de forma (velocidad, *ride*, movimiento lateral) da más valor en casa."),

  H2("Cómo leer los números"),
  b("**100 = promedio de la LMB;** 110 muy bueno; 120+ élite. Stuff+ = la bola; Location+ = dónde la puso; Pitching+ = todo junto."),
  // semáforo con puntos de color, igual que en el dashboard (sin emojis: el PDF no incrusta la fuente de emojis)
  new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { after: 50, line: 252 }, children: [
    ...runs("**Semáforo:** "),
    new TextRun({ text: "● ", color: "2E9E5B", font: FONT, size: 21 }), ...runs("confiable · "),
    new TextRun({ text: "● ", color: "E3A21A", font: FONT, size: 21 }), ...runs("con cautela · "),
    new TextRun({ text: "● ", color: "D64545", font: FONT, size: 21 }), ...runs("pocos lanzamientos para creerle al número.")] }),

  H2("Lo que no sabemos (todavía)"),
  b("Los datos no identifican al Harp Helú: los resultados son para los **6 estadios de altitud extrema**. Con el nombre de los estadios se podría afinar."),
  b("El modelo subestima la pérdida de la recta en la altura (predice −0.30 carreras por 100 lanzamientos; se observan −0.78): tomar su delta como un piso."),
];

save(doc(c, "Recomendaciones"), "one_pager.docx");
