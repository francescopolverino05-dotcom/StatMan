import { c } from "./i18n";

export const tabs = [
  {
    id: "profile",
    path: "",
    label: c("Profile", "Profilo", "Perfil"),
  },
  {
    id: "match",
    path: "/match-interpretation",
    label: c(
      "Match interpretation",
      "Lettura della partita",
      "Interpretación del partido",
    ),
  },
  {
    id: "beliefs",
    path: "/beliefs",
    label: c(
      "Coaching beliefs",
      "Convinzioni",
      "Convicciones",
    ),
  },
  {
    id: "training",
    path: "/training",
    label: c(
      "Training drills",
      "Esercitazioni",
      "Ejercicios",
    ),
  },
  {
    id: "identity",
    path: "/player-identity",
    label: c(
      "Player identity",
      "Identità del giocatore",
      "Identidad del jugador",
    ),
  },
] as const;

export type TabId = (typeof tabs)[number]["id"];

export const ui = {
  skip: c(
    "Skip to content",
    "Vai al contenuto",
    "Ir al contenido",
  ),
  language: c("Language", "Lingua", "Idioma"),
  sections: c("Sections", "Sezioni", "Secciones"),
  getInTouch: c("Get in touch", "Contatti", "Contacto"),
  cv: c("One-page CV", "CV in una pagina", "CV en una página"),
  print: c(
    "Print / save as PDF",
    "Stampa / salva in PDF",
    "Imprimir / guardar en PDF",
  ),
  backToSite: c(
    "Back to site",
    "Torna al sito",
    "Volver al sitio",
  ),
  open: c("Open", "Apri", "Abrir"),
  present: c("present", "oggi", "actualidad"),
  since: c("Since", "Dal", "Desde"),
  inPreparationTitle: c(
    "In preparation",
    "In preparazione",
    "En preparación",
  ),
  inPreparationBody: c(
    "Antonio’s own notes and the video clips for this section are being added.",
    "Le note di Antonio e i video di questa sezione sono in fase di inserimento.",
    "Las notas de Antonio y los vídeos de esta sección se están añadiendo.",
  ),
  textToCome: c(
    "Antonio’s notes to come",
    "Note di Antonio in arrivo",
    "Notas de Antonio próximamente",
  ),
  videoToCome: c(
    "Video to come",
    "Video in arrivo",
    "Vídeo próximamente",
  ),
  playVideo: c(
    "Play video",
    "Riproduci il video",
    "Reproducir el vídeo",
  ),
  notFoundTitle: c(
    "This page is not on the team sheet.",
    "Questa pagina non è in distinta.",
    "Esta página no está en la convocatoria.",
  ),
  notFoundBody: c(
    "The address may have changed. The profile page is the best place to start again.",
    "L’indirizzo potrebbe essere cambiato. Il profilo è il punto migliore da cui ripartire.",
    "Puede que la dirección haya cambiado. El perfil es el mejor punto para volver a empezar.",
  ),
  notFoundAction: c(
    "Go to the profile",
    "Vai al profilo",
    "Ir al perfil",
  ),
  year: c("year", "anno", "año"),
  years: c("years", "anni", "años"),
  month: c("month", "mese", "mes"),
  months: c("months", "mesi", "meses"),
};
