import { c, type Copy } from "./i18n";

/**
 * Everything on the Profile tab and the one-page CV.
 * Coaching dates follow Antonio's Transfermarkt coaching profile:
 * https://www.transfermarkt.it/antonio-nocerino/profil/trainer/76468
 */

export const site = {
  name: "Antonio Nocerino",
  initials: "AN",
  /** Shows the "In preparation" strip on the four coaching tabs. Set to false once his content is in. */
  inPreparation: true,
  /** Path under /public (for example "/antonio.jpg"). Empty shows the monogram card instead. */
  photo: "/antonio-nocerino.jpg",
  role: c(
    "Head coach, SSC Napoli Under-19",
    "Allenatore, SSC Napoli Under 19",
    "Entrenador, SSC Napoli Sub-19",
  ),
  kicker: c(
    "Head coach · UEFA Pro Licence · Former Italy international",
    "Allenatore · Licenza UEFA Pro · Ex nazionale italiano",
    "Entrenador · Licencia UEFA Pro · Exinternacional italiano",
  ),
  /** His own wording, from his CV. */
  lede: c(
    "Ex professional player with a UEFA Pro coaching licence.",
    "Ex calciatore professionista con licenza UEFA Pro.",
    "Exjugador profesional con licencia UEFA Pro.",
  ),
  /** Leave a field empty to hide it. With every field empty the contact block says details are on their way. */
  contact: {
    email: "",
    phone: "",
    linkedin: "https://www.linkedin.com/in/antonio-nocerino-95a2711a5/",
    /** Agent or representative, shown as plain text. */
    representation: "",
  },
  /** Temporary. Remove this credit once the CV is finished. */
  credit: {
    label: c(
      "Site and analysis by Francesco Polverino",
      "Sito e analisi di Francesco Polverino",
      "Sitio y análisis de Francesco Polverino",
    ),
    href: "https://francesco-polverino.apps.grok.bot",
  },
};

export const heroFacts: { label: Copy; value: Copy }[] = [
  {
    label: c("Now", "Oggi", "Ahora"),
    value: c(
      "SSC Napoli Under-19 · Head coach",
      "SSC Napoli Under 19 · Allenatore",
      "SSC Napoli Sub-19 · Entrenador",
    ),
  },
  {
    label: c("Licences", "Licenze", "Licencias"),
    value: c(
      "UEFA Pro · UEFA A · UEFA B",
      "UEFA Pro · UEFA A · UEFA B",
      "UEFA Pro · UEFA A · UEFA B",
    ),
  },
  {
    label: c(
      "Season 2026/27",
      "Stagione 2026/27",
      "Temporada 2026/27",
    ),
    value: c(
      "Primavera 2 · UEFA Youth League · Coppa Italia Primavera",
      "Primavera 2 · UEFA Youth League · Coppa Italia Primavera",
      "Primavera 2 · UEFA Youth League · Coppa Italia Primavera",
    ),
  },
  {
    label: c("As a player", "Da calciatore", "Como jugador"),
    value: c(
      "Midfielder · 15 caps for Italy",
      "Centrocampista · 15 presenze in Nazionale Italiana",
      "Centrocampista · 15 partidos con Italia",
    ),
  },
];

export const profile = {
  kicker: c("Profile", "Profilo", "Perfil"),
  title: c("Who am I?", "Chi sono?", "¿Quién soy?"),
  paragraphs: [
    c(
      "Former professional soccer player with over 15 years of experience in top European leagues, including Serie A and Major League Soccer (MLS). Known for versatility as a midfielder, exceptional work rate, and leadership on and off the field.",
      "Ex calciatore professionista con oltre 15 anni di esperienza nei principali campionati europei, tra cui la Serie A e la Major League Soccer (MLS). Conosciuto per la versatilità da centrocampista, per la grande quantità di lavoro e per la leadership dentro e fuori dal campo.",
      "Exfutbolista profesional con más de 15 años de experiencia en las principales ligas europeas, incluida la Serie A y la Major League Soccer (MLS). Conocido por su versatilidad como centrocampista, su gran capacidad de trabajo y su liderazgo dentro y fuera del campo.",
    ),
    c(
      "Transitioned to a coaching career, focusing on youth development and tactical training. Skilled in game analysis, team management, and player mentoring.",
      "Passato alla carriera da allenatore, con un’attenzione allo sviluppo dei giovani e alla preparazione tattica. Competente nell’analisi della gara, nella gestione della squadra e nell’affiancamento dei giocatori.",
      "Pasó a la carrera de entrenador, centrado en el desarrollo de jóvenes y en el trabajo táctico. Hábil en el análisis del juego, la gestión del equipo y el acompañamiento de los jugadores.",
    ),
  ],
  facts: [
    {
      label: c("Born", "Nato", "Nacimiento"),
      value: c(
        "Naples, 9 April 1985",
        "Napoli, 9 aprile 1985",
        "Nápoles, 9 de abril de 1985",
      ),
    },
    {
      label: c("Licences", "Licenze", "Licencias"),
      value: c(
        "UEFA Pro · UEFA A · UEFA B",
        "UEFA Pro · UEFA A · UEFA B",
        "UEFA Pro · UEFA A · UEFA B",
      ),
    },
    {
      label: c("Languages", "Lingue", "Idiomas"),
      value: c(
        "Italian (mother tongue) · English · Spanish (fluent)",
        "Italiano (madrelingua) · inglese · spagnolo (fluenti)",
        "Italiano (lengua materna) · inglés · español (fluidos)",
      ),
    },
    {
      label: c(
        "Coaching since",
        "In panchina dal",
        "Entrenador desde",
      ),
      value: c(
        "January 2020",
        "gennaio 2020",
        "enero de 2020",
      ),
    },
  ],
};

export const method = {
  kicker: c("02 — Method", "02 — Metodo", "02 — Método"),
  title: c(
    "My work process",
    "Il mio processo di lavoro",
    "Mi proceso de trabajo",
  ),
  intro: c(
    "Four chapters, each with its own page.",
    "Quattro capitoli, ognuno con la sua pagina.",
    "Cuatro capítulos, cada uno con su página.",
  ),
  cards: {
    match: c(
      "How each moment of the match is read: with the ball, without it, in transition and at set pieces.",
      "Come viene letto ogni momento della gara: con la palla, senza, in transizione e sulle palle inattive.",
      "Cómo se lee cada momento del partido: con balón, sin balón, en transición y a balón parado.",
    ),
    beliefs: c(
      "The convictions behind the work, in his own words.",
      "Le convinzioni dietro al lavoro, con le sue parole.",
      "Las convicciones que hay detrás del trabajo, con sus propias palabras.",
    ),
    training: c(
      "The exercises, filmed on the training pitch and then shown again in the match.",
      "Le esercitazioni, filmate in allenamento e poi riviste in partita.",
      "Los ejercicios, grabados en el entrenamiento y vistos de nuevo en el partido.",
    ),
    identity: c(
      "What each position is asked to be, role by role.",
      "Che cosa si chiede a ogni ruolo, posizione per posizione.",
      "Lo que se le pide a cada puesto, posición por posición.",
    ),
  },
};

export type CareerEntry = {
  club: string;
  /** Crest in /public, used to identify the club. */
  logo: string;
  /** A neon mark that disappears on a light page. */
  plate?: "dark";
  place: Copy;
  role: Copy;
  /** ISO dates. No end date means he is still in the role. */
  start: string;
  end?: string;
  /**
   * How long he says he was there, when that differs from the dates.
   * Plain duration only, no "about".
   */
  span?: Copy;
  note: Copy;
};

export const career = {
  kicker: c(
    "Coaching",
    "In panchina",
    "Banquillo",
  ),
  title: c("The path", "Il percorso", "El camino"),
  intro: c(
    "Academy, youth sector, senior football abroad, then home to Naples.",
    "Academy, settore giovanile, prime squadre all’estero, poi il ritorno a Napoli.",
    "Academia, fútbol base, primeros equipos en el extranjero y, después, la vuelta a Nápoles.",
  ),
  entries: [
    {
      club: "SSC Napoli Under-19",
      logo: "/crests/napoli.png",
      place: c("Naples, Italy", "Napoli, Italia", "Nápoles, Italia"),
      role: c("Head coach", "Allenatore", "Entrenador"),
      start: "2026-07-24",
      note: c(
        "Primavera 2, UEFA Youth League and Coppa Italia Primavera in 2026/27.",
        "Primavera 2, UEFA Youth League e Coppa Italia Primavera nel 2026/27.",
        "Primavera 2, UEFA Youth League y Coppa Italia Primavera en 2026/27.",
      ),
    },
    {
      club: "Las Vegas Lights FC",
      logo: "/crests/lights.png",
      plate: "dark",
      place: c("Las Vegas, USA", "Las Vegas, USA", "Las Vegas, EE. UU."),
      role: c("Head coach", "Allenatore", "Entrenador"),
      start: "2025-01-09",
      end: "2025-07-31",
      note: c(
        "Senior head coach in the USL Championship.",
        "Allenatore della prima squadra in USL Championship.",
        "Entrenador del primer equipo en la USL Championship.",
      ),
    },
    {
      club: "Miami FC",
      logo: "/crests/miami.png",
      place: c("Miami, USA", "Miami, USA", "Miami, EE. UU."),
      role: c("Head coach", "Allenatore", "Entrenador"),
      start: "2023-11-14",
      end: "2024-10-16",
      span: c(
        "A year",
        "Un anno",
        "Un año",
      ),
      note: c(
        "First senior head-coach role, in the USL Championship.",
        "Primo incarico da allenatore di prima squadra, in USL Championship.",
        "Primera etapa como entrenador de un primer equipo, en la USL Championship.",
      ),
    },
    {
      club: "Potenza Calcio",
      logo: "/crests/potenza.png",
      place: c("Potenza, Italy", "Potenza, Italia", "Potenza, Italia"),
      role: c(
        "Head of youth sector · Under-19 head coach",
        "Responsabile del settore giovanile · Allenatore Under 19",
        "Responsable del fútbol base · Entrenador del Sub-19",
      ),
      start: "2022-07-09",
      end: "2023-06-02",
      span: c(
        "A year",
        "Un anno",
        "Un año",
      ),
      note: c(
        "Led the club’s youth sector while coaching its Under-19s.",
        "Alla guida del settore giovanile del club e, insieme, dell’Under 19.",
        "Al frente del fútbol base del club y, a la vez, de su Sub-19.",
      ),
    },
    {
      club: "Orlando City SC Academy",
      logo: "/crests/orlando.png",
      place: c("Orlando, USA", "Orlando, USA", "Orlando, EE. UU."),
      role: c("Youth coach", "Allenatore giovanile", "Entrenador de formación"),
      start: "2020-01-24",
      end: "2022-06-30",
      span: c(
        "A year and a half",
        "Un anno e mezzo",
        "Un año y medio",
      ),
      note: c(
        "Began the day after retiring as a player, at the club he had played for in MLS.",
        "Ha iniziato il giorno dopo il ritiro, nel club in cui aveva giocato in MLS.",
        "Empezó al día siguiente de retirarse, en el club en el que había jugado en la MLS.",
      ),
    },
  ] as CareerEntry[],
};

export const playing = {
  kicker: c(
    "Playing career",
    "Carriera da calciatore",
    "Carrera como jugador",
  ),
  title: c(
    "Before the dugout",
    "Prima della panchina",
    "Antes del banquillo",
  ),
  intro: c(
    "Midfielder, professional from 2003 to 2020. Came through the youth systems of Juventus and Avellino.",
    "Centrocampista, professionista dal 2003 al 2020. Cresciuto nei settori giovanili di Juventus e Avellino.",
    "Centrocampista, profesional de 2003 a 2020. Formado en las canteras de la Juventus y el Avellino.",
  ),
  honours: [
    {
      figure: "15",
      label: c(
        "caps for Italy",
        "presenze in Nazionale Italiana",
        "partidos con Italia",
      ),
    },
    {
      figure: "2012",
      label: c(
        "European Championship runner-up",
        "Vicecampione d’Europa",
        "Subcampeón de Europa",
      ),
    },
    {
      figure: "2008",
      label: c(
        "Olympic Games with Italy",
        "Olimpiadi con l’Italia",
        "Juegos Olímpicos con Italia",
      ),
    },
    {
      figure: "2011–14",
      label: c(
        "Champions League with AC Milan",
        "Champions League con il Milan",
        "Champions League con el AC Milan",
      ),
    },
  ],
  national: {
    name: c(
      "Italy national team",
      "Nazionale Italiana",
      "Selección de Italia",
    ),
    logo: "/crests/italia.svg",
    years: "2007–2012",
    apps: 15,
    note: c(
      "Euro 2012 runner-up · 2008 Olympic Games",
      "Vicecampione d’Europa 2012 · Olimpiadi 2008",
      "Subcampeón de Europa 2012 · Juegos Olímpicos 2008",
    ),
  },
  clubsLabel: c("Clubs", "Squadre", "Clubes"),
  /** One line under the crests. The figure is every competition, not the league alone. */
  appsNote: c(
    "The number is appearances, in every competition.",
    "Il numero sono le presenze, in ogni competizione.",
    "La cifra son los partidos, en todas las competiciones.",
  ),
  clubs: [
    { name: "Avellino", years: "2003–04", apps: 34, logo: "/crests/avellino.png" },
    { name: "Genoa", years: "2004–06", apps: 5, logo: "/crests/genoa.png" },
    { name: "Catanzaro", years: "2005", apps: 21, logo: "/crests/catanzaro.png" },
    { name: "Crotone", years: "2005", apps: 15, logo: "/crests/crotone.png" },
    { name: "Messina", years: "2006", apps: 10, logo: "/crests/messina.png" },
    { name: "Piacenza", years: "2006–07", apps: 39, logo: "/crests/piacenza.png" },
    { name: "Juventus", years: "2007–08", apps: 36, logo: "/crests/juventus.png" },
    { name: "Palermo", years: "2008–11", apps: 122, logo: "/crests/palermo.png" },
    { name: "AC Milan", years: "2011–16", apps: 96, logo: "/crests/milan.png" },
    { name: "West Ham United", years: "2014", apps: 10, logo: "/crests/westham.png" },
    { name: "Torino", years: "2014–15", apps: 11, logo: "/crests/torino.png" },
    { name: "Parma", years: "2015", apps: 21, logo: "/crests/parma.png" },
    { name: "Orlando City", years: "2016–17", apps: 55, logo: "/crests/orlando.png" },
    { name: "Benevento", years: "2018", apps: 9, logo: "/crests/benevento.png" },
  ],
};

export const contact = {
  kicker: c("Contact", "Contatti", "Contacto"),
  title: c(
    "Get in touch",
    "Per mettersi in contatto",
    "Para ponerse en contacto",
  ),
  body: c(
    "For clubs, sporting directors and federations who want to talk football.",
    "Per club, direttori sportivi e federazioni che vogliono parlare di calcio.",
    "Para clubes, directores deportivos y federaciones que quieran hablar de fútbol.",
  ),
  pending: c(
    "Contact details will be added here shortly.",
    "I recapiti saranno aggiunti qui a breve.",
    "Los datos de contacto se añadirán aquí en breve.",
  ),
  emailLabel: c("Email", "Email", "Correo"),
  phoneLabel: c("Phone", "Telefono", "Teléfono"),
  linkedinLabel: c("LinkedIn", "LinkedIn", "LinkedIn"),
  representationLabel: c(
    "Representation",
    "Procuratore",
    "Representación",
  ),
};
