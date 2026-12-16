import { c, type Copy } from "./i18n";

/**
 * The four coaching tabs.
 *
 * Text: a field left as `null` shows "Antonio's notes to come" on the page.
 * Replace it with c("English", "Italiano", "Español").
 *
 * Video: a field left as `null` shows an empty frame. Replace it with a link:
 *   "https://vimeo.com/123456789"            Vimeo (unlisted links with a hash also work)
 *   "https://youtu.be/abcdefghijk"           YouTube
 *   "/videos/pressing-drill.mp4"             a file placed in public/videos
 */

export type Text = Copy | null;
export type VideoLink = string | null;

/* ------------------------------------------------------------------ */
/* Match interpretation                                                */
/* ------------------------------------------------------------------ */

export type MatchMoment = { id: string; title: Copy; notes: Text };

export type MatchPhase = {
  id: string;
  title: Copy;
  video: VideoLink;
  videoCaption: Text;
  moments: MatchMoment[];
};

export const matchInterpretation = {
  title: c(
    "Match interpretation",
    "Lettura della partita",
    "Interpretación del partido",
  ),
  intro: c(
    "How the team is asked to read the match, phase by phase, with clips from games.",
    "Come la squadra è chiamata a leggere la partita, fase per fase, con clip di gara.",
    "Cómo se le pide al equipo que lea el partido, fase a fase, con clips de los encuentros.",
  ),
  clipLabel: c("Match clip", "Clip di gara", "Clip del partido"),
  phases: [
    {
      id: "in-possession",
      title: c("In possession", "Fase di possesso", "Con balón"),
      video: null,
      videoCaption: null,
      moments: [
        {
          id: "build-up",
          title: c("Build-up", "Costruzione", "Salida de balón"),
          notes: null,
        },
        {
          id: "progression",
          title: c("Progression", "Sviluppo", "Progresión"),
          notes: null,
        },
        {
          id: "final-third",
          title: c(
            "Final third",
            "Rifinitura e finalizzazione",
            "Último tercio",
          ),
          notes: null,
        },
      ],
    },
    {
      id: "out-of-possession",
      title: c(
        "Out of possession",
        "Fase di non possesso",
        "Sin balón",
      ),
      video: null,
      videoCaption: null,
      moments: [
        {
          id: "high-press",
          title: c("High press", "Pressione alta", "Presión alta"),
          notes: null,
        },
        {
          id: "mid-block",
          title: c("Mid block", "Blocco medio", "Bloque medio"),
          notes: null,
        },
        {
          id: "defending-the-box",
          title: c(
            "Defending the box",
            "Difesa dell’area",
            "Defensa del área",
          ),
          notes: null,
        },
      ],
    },
    {
      id: "transitions",
      title: c("Transitions", "Transizioni", "Transiciones"),
      video: null,
      videoCaption: null,
      moments: [
        {
          id: "ball-won",
          title: c(
            "After winning the ball",
            "Palla riconquistata",
            "Tras recuperar el balón",
          ),
          notes: null,
        },
        {
          id: "ball-lost",
          title: c(
            "After losing the ball",
            "Palla persa",
            "Tras perder el balón",
          ),
          notes: null,
        },
      ],
    },
    {
      id: "set-pieces",
      title: c(
        "Set pieces",
        "Palle inattive",
        "Balón parado",
      ),
      video: null,
      videoCaption: null,
      moments: [
        {
          id: "set-pieces-for",
          title: c("Attacking", "A favore", "Ofensivo"),
          notes: null,
        },
        {
          id: "set-pieces-against",
          title: c("Defending", "Contro", "Defensivo"),
          notes: null,
        },
      ],
    },
  ] as MatchPhase[],
};

/* ------------------------------------------------------------------ */
/* Coaching beliefs                                                    */
/* ------------------------------------------------------------------ */

export type Belief = { id: string; theme: Copy; statement: Text; body: Text };

export const beliefs = {
  title: c(
    "Coaching beliefs",
    "Convinzioni",
    "Convicciones",
  ),
  intro: c(
    "What Antonio holds to, whatever the team, the level or the result.",
    "Ciò a cui Antonio resta fedele, qualunque sia la squadra, la categoria o il risultato.",
    "Aquello a lo que Antonio se mantiene fiel, sea cual sea el equipo, la categoría o el resultado.",
  ),
  /** The opening line of the page, in his own words. */
  openingStatement: null as Text,
  openingLabel: c(
    "Opening statement",
    "Dichiarazione d’apertura",
    "Declaración inicial",
  ),
  items: [
    {
      id: "player",
      theme: c("The player", "Il giocatore", "El jugador"),
      statement: null,
      body: null,
    },
    {
      id: "team",
      theme: c("The team", "La squadra", "El equipo"),
      statement: null,
      body: null,
    },
    {
      id: "training",
      theme: c("The training week", "La settimana di lavoro", "La semana de trabajo"),
      statement: null,
      body: null,
    },
    {
      id: "match",
      theme: c("The match", "La partita", "El partido"),
      statement: null,
      body: null,
    },
    {
      id: "staff",
      theme: c("The staff", "Lo staff", "El cuerpo técnico"),
      statement: null,
      body: null,
    },
    {
      id: "development",
      theme: c(
        "Development",
        "La crescita",
        "El desarrollo",
      ),
      statement: null,
      body: null,
    },
  ] as Belief[],
};

/* ------------------------------------------------------------------ */
/* Training drills                                                     */
/* ------------------------------------------------------------------ */

export type Drill = {
  id: string;
  title: Copy;
  /** Short facts about the set-up: numbers, space, time. */
  setup: { label: Copy; value: Copy }[];
  objective: Text;
  coachingPoints: Text[];
  trainingVideo: VideoLink;
  matchVideo: VideoLink;
  /** One line on what to look for in the match clip. */
  matchNote: Text;
};

const label = {
  format: c("Format", "Formato", "Formato"),
  space: c("Space", "Spazio", "Espacio"),
  time: c("Time", "Durata", "Duración"),
};

export const training = {
  title: c(
    "Training drills",
    "Esercitazioni",
    "Ejercicios de entrenamiento",
  ),
  intro: c(
    "Each exercise is shown twice: first on the training pitch, then in the match it was built for.",
    "Ogni esercitazione si vede due volte: prima in allenamento, poi nella partita per cui è stata pensata.",
    "Cada ejercicio se ve dos veces: primero en el entrenamiento y después en el partido para el que se diseñó.",
  ),
  trainingLabel: c(
    "On the training pitch",
    "In allenamento",
    "En el entrenamiento",
  ),
  matchLabel: c("In the match", "In partita", "En el partido"),
  objectiveLabel: c("Objective", "Obiettivo", "Objetivo"),
  pointsLabel: c(
    "Coaching points",
    "Punti chiave",
    "Puntos clave",
  ),
  /* Names and set-ups are taken from the Napoli Under-19 session plans of September 2026. */
  drills: [
    {
      id: "4v2",
      title: c(
        "4v2 technical activation",
        "Attivazione tecnica 4 contro 2",
        "Activación técnica 4 contra 2",
      ),
      setup: [
        { label: label.format, value: c("4v2", "4 vs 2", "4 vs 2") },
        {
          label: label.time,
          value: c(
            "6 repetitions of 1′30″",
            "6 ripetizioni da 1′30″",
            "6 repeticiones de 1′30″",
          ),
        },
      ],
      objective: null,
      coachingPoints: [null, null, null],
      trainingVideo: null,
      matchVideo: null,
      matchNote: null,
    },
    {
      id: "pressing-games",
      title: c(
        "Pressing games, mini-tournament",
        "Partite a pressione, mini torneo",
        "Partidos de presión, minitorneo",
      ),
      setup: [
        {
          label: label.format,
          value: c(
            "3 teams, two rounds",
            "3 squadre, andata e ritorno",
            "3 equipos, ida y vuelta",
          ),
        },
        {
          label: label.time,
          value: c(
            "3-minute games, 18′ in total",
            "Partite da 3′, 18′ in totale",
            "Partidos de 3′, 18′ en total",
          ),
        },
      ],
      objective: null,
      coachingPoints: [null, null, null],
      trainingVideo: null,
      matchVideo: null,
      matchNote: null,
    },
    {
      id: "attack-v-defence",
      title: c(
        "Attack against defence",
        "Attacco contro difesa",
        "Ataque contra defensa",
      ),
      setup: [
        {
          label: label.format,
          value: c(
            "8v6, then 10v8",
            "8 vs 6, poi 10 vs 8",
            "8 vs 6, después 10 vs 8",
          ),
        },
        { label: label.time, value: c("20′", "20′", "20′") },
      ],
      objective: null,
      coachingPoints: [null, null, null],
      trainingVideo: null,
      matchVideo: null,
      matchNote: null,
    },
    {
      id: "tactical-possession",
      title: c(
        "Tactical possession",
        "Possesso tattico",
        "Posesión táctica",
      ),
      setup: [
        { label: label.space, value: c("40 × 40 m", "40 × 40 m", "40 × 40 m") },
        { label: label.time, value: c("20′", "20′", "20′") },
      ],
      objective: null,
      coachingPoints: [null, null, null],
      trainingVideo: null,
      matchVideo: null,
      matchNote: null,
    },
  ] as Drill[],
};

/* ------------------------------------------------------------------ */
/* Player identity                                                     */
/* ------------------------------------------------------------------ */

export type Role = {
  id: string;
  title: Copy;
  /** Where the role stands on the pitch diagram, as percentages (x from the left, y from the top; the team attacks upwards). */
  spots: { x: number; y: number }[];
  withBall: Text;
  withoutBall: Text;
  character: Text;
};

export const identity = {
  title: c(
    "Player identity",
    "Identità del giocatore",
    "Identidad del jugador",
  ),
  intro: c(
    "What each position is asked to be: with the ball, without it, and as a person in the group.",
    "Che cosa si chiede a ogni ruolo: con la palla, senza, e come persona nel gruppo.",
    "Lo que se le pide a cada puesto: con balón, sin balón y como persona dentro del grupo.",
  ),
  /** The shape written on the Napoli Under-19 session plans. Change the label and the spots together. */
  formation: "3-4-2-1",
  formationLabel: c("Shape", "Modulo", "Sistema"),
  pickLabel: c(
    "Choose a position",
    "Scegli un ruolo",
    "Elige un puesto",
  ),
  withBallLabel: c("With the ball", "Con la palla", "Con balón"),
  withoutBallLabel: c("Without the ball", "Senza palla", "Sin balón"),
  characterLabel: c("Character", "Carattere", "Carácter"),
  roles: [
    {
      id: "goalkeeper",
      title: c("Goalkeeper", "Portiere", "Portero"),
      spots: [{ x: 50, y: 91 }],
      withBall: null,
      withoutBall: null,
      character: null,
    },
    {
      id: "wide-centre-backs",
      title: c(
        "Wide centre-backs",
        "Braccetti",
        "Centrales exteriores",
      ),
      spots: [
        { x: 24, y: 74 },
        { x: 76, y: 74 },
      ],
      withBall: null,
      withoutBall: null,
      character: null,
    },
    {
      id: "central-centre-back",
      title: c(
        "Central centre-back",
        "Difensore centrale",
        "Central del medio",
      ),
      spots: [{ x: 50, y: 78 }],
      withBall: null,
      withoutBall: null,
      character: null,
    },
    {
      id: "wing-backs",
      title: c("Wing-backs", "Quinti", "Carrileros"),
      spots: [
        { x: 10, y: 50 },
        { x: 90, y: 50 },
      ],
      withBall: null,
      withoutBall: null,
      character: null,
    },
    {
      id: "central-midfielders",
      title: c(
        "Central midfielders",
        "Centrocampisti centrali",
        "Mediocentros",
      ),
      spots: [
        { x: 37, y: 55 },
        { x: 63, y: 55 },
      ],
      withBall: null,
      withoutBall: null,
      character: null,
    },
    {
      id: "attacking-midfielders",
      title: c(
        "Attacking midfielders",
        "Trequartisti",
        "Mediapuntas",
      ),
      spots: [
        { x: 32, y: 31 },
        { x: 68, y: 31 },
      ],
      withBall: null,
      withoutBall: null,
      character: null,
    },
    {
      id: "striker",
      title: c("Striker", "Centravanti", "Delantero centro"),
      spots: [{ x: 50, y: 15 }],
      withBall: null,
      withoutBall: null,
      character: null,
    },
  ] as Role[],
};
