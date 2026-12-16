import type { ReactNode } from "react";
import { tx, type Locale } from "../content/i18n";
import { career, contact, heroFacts, playing, profile, site } from "../content/profile";
import { ui } from "../content/ui";
import { monthYear, timeInRole } from "../lib/format";

function find<T extends { label: { en: string } }>(items: T[], en: string): T {
  const item = items.find((entry) => entry.label.en === en);
  if (!item) throw new Error(`Missing fact: ${en}`);
  return item;
}

function Section({ title, children }: { title?: string; children: ReactNode }) {
  return (
    <section>
      {title ? (
        <h2 className="flex items-center gap-3 text-[9pt] leading-none font-semibold tracking-[0.2em] text-gold-deep uppercase [font-family:var(--font-sans)]">
          {title}
          <span className="h-px flex-1 bg-line" />
        </h2>
      ) : null}
      {children}
    </section>
  );
}

function Fact({ label, children }: { label?: string; children: ReactNode }) {
  return (
    <div>
      {label ? (
        <dt className="text-[7pt] leading-none font-medium tracking-[0.16em] text-gold-deep uppercase">{label}</dt>
      ) : null}
      <dd className="mt-[1.2mm] text-[9pt] leading-snug text-ink">{children}</dd>
    </div>
  );
}

function Lines({ value }: { value: string }) {
  return (
    <>
      {value.split(" · ").map((line) => (
        <span key={line} className="block">
          {line}
        </span>
      ))}
    </>
  );
}

/** The A4 sheet that replaces the web layout when printing. Screen never shows it. */
export function CvPrint({ locale, qr }: { locale: Locale; qr: string }) {
  const { linkedin, email, phone, representation } = site.contact;
  const [linkedinHost, linkedinHandle] = linkedin
    .replace(/^https?:\/\/(www\.)?/, "")
    .replace(/\/$/, "")
    .split(/(?<=\/in\/)/);
  const contactLine = [email, phone, representation].filter(Boolean);
  const heroFact = (en: string) => find(heroFacts, en);
  const profileFact = (en: string) => find(profile.facts, en);
  const national = playing.national;

  return (
    <div className="cv-print hidden print:flex">
      <header className="flex items-start justify-between gap-8 border-b-2 border-ink pb-[5mm]">
        <div className="min-w-0">
          <p className="text-[8pt] font-medium tracking-[0.2em] text-gold-deep uppercase">{tx(site.kicker, locale)}</p>
          <h1 className="mt-[2.5mm] text-[34pt] leading-[0.95] font-semibold tracking-wide text-ink normal-case">
            {site.name}
          </h1>
          <p className="mt-[2.5mm] text-[12pt] leading-tight text-muted-foreground">{tx(site.role, locale)}</p>
          <p className="mt-[3.5mm] max-w-[118mm] text-[9.5pt] leading-snug text-ink">{tx(site.lede, locale)}</p>
          {contactLine.length > 0 ? (
            <p className="mt-[2mm] text-[8.5pt] text-muted-foreground">{contactLine.join(" · ")}</p>
          ) : null}
        </div>
        {linkedin ? (
          <a href={linkedin} className="block w-[31mm] shrink-0 text-center no-underline">
            <span
              aria-hidden="true"
              className="mx-auto block size-[28mm] [&>svg]:size-full"
              dangerouslySetInnerHTML={{ __html: qr }}
            />
            <span className="mt-[1.5mm] block text-[8pt] leading-none font-semibold text-ink">
              {tx(contact.linkedinLabel, locale)}
            </span>
            <span className="mt-[0.8mm] block text-[5.8pt] leading-tight text-muted-foreground">
              {linkedinHost}
              <span className="block">{linkedinHandle}</span>
            </span>
          </a>
        ) : null}
      </header>

      <div className="grid min-h-0 flex-1 grid-cols-[52mm_1fr] gap-x-[9mm] pt-[6mm]">
        <aside className="flex flex-col justify-between border-r border-line pr-[7mm]">
          <Section>
            <dl className="space-y-[3.6mm]">
              <Fact label={tx(profileFact("Born").label, locale)}>{tx(profileFact("Born").value, locale)}</Fact>
              <Fact label={tx(profileFact("Languages").label, locale)}>
                <Lines value={tx(profileFact("Languages").value, locale)} />
              </Fact>
              <Fact label={tx(heroFact("Licences").label, locale)}>
                {tx(heroFact("Licences").value, locale)}
              </Fact>
              <Fact label={tx(profileFact("Coaching since").label, locale)}>
                {tx(profileFact("Coaching since").value, locale)}
              </Fact>
            </dl>
          </Section>

          <Section title={tx(heroFact("Now").label, locale)}>
            <dl className="mt-[4mm] space-y-[3.6mm]">
              <Fact>
                <Lines value={tx(heroFact("Now").value, locale)} />
              </Fact>
              <Fact label={tx(heroFacts[2].label, locale)}>
                <Lines value={tx(heroFacts[2].value, locale)} />
              </Fact>
            </dl>
          </Section>

          <Section title={tx(playing.clubsLabel, locale)}>
            <ul className="mt-[3.5mm] space-y-[1.5mm]">
              {playing.clubs.map((club) => (
                <li key={`${club.name}-${club.years}`} className="flex items-center gap-[2.2mm]">
                  <img src={club.logo} alt="" className="size-[4.6mm] shrink-0 object-contain" />
                  <span className="text-[8pt] leading-[1.12] text-ink">
                    {club.name}
                    <span className="block text-[6.8pt] text-muted-foreground">
                      {club.years} · {club.apps}
                    </span>
                  </span>
                </li>
              ))}
            </ul>
            <p className="mt-[2.5mm] text-[6.3pt] leading-tight text-muted-foreground">{tx(playing.appsNote, locale)}</p>
          </Section>
        </aside>

        <main className="flex min-w-0 flex-col justify-between">
          <Section title={tx(profile.title, locale)}>
            <div className="mt-[3.5mm] space-y-[2.2mm] text-[9pt] leading-[1.5] text-ink/80">
              {profile.paragraphs.map((paragraph) => (
                <p key={paragraph.en}>{tx(paragraph, locale)}</p>
              ))}
            </div>
          </Section>

          <Section title={tx(career.title, locale)}>
            <ol className="mt-[4mm] space-y-[4mm]">
              {career.entries.map((entry) => (
                <li key={entry.club} className="grid grid-cols-[34mm_1fr] gap-x-[3mm]">
                  <p className="pt-[0.6mm] text-[7pt] leading-snug font-medium whitespace-nowrap text-muted-foreground uppercase">
                    {monthYear(entry.start, locale)} — {entry.end ? monthYear(entry.end, locale) : tx(ui.present, locale)}
                    {entry.end ? (
                      <span className="block font-normal normal-case">
                        {entry.span ? tx(entry.span, locale) : timeInRole(entry.start, entry.end, locale)}
                      </span>
                    ) : null}
                  </p>
                  <div className="flex gap-[2.5mm]">
                    <img src={entry.logo} alt="" className="mt-[0.4mm] size-[6mm] shrink-0 object-contain" />
                    <div className="min-w-0">
                      <h3 className="text-[10.5pt] leading-tight text-ink">{entry.club}</h3>
                      <p className="mt-[0.4mm] text-[8.5pt] leading-tight text-ink">
                        {tx(entry.role, locale)}
                        <span className="text-muted-foreground"> · {tx(entry.place, locale)}</span>
                      </p>
                      <p className="mt-[0.4mm] text-[8pt] leading-tight text-muted-foreground">{tx(entry.note, locale)}</p>
                    </div>
                  </div>
                </li>
              ))}
            </ol>
          </Section>

          <Section title={tx(playing.title, locale)}>
            <p className="mt-[3.5mm] text-[9pt] leading-snug text-muted-foreground">{tx(playing.intro, locale)}</p>
            <div className="mt-[3.5mm] flex items-center gap-[4mm] border-l-[1.2mm] border-gold-deep bg-muted/60 px-[4mm] py-[3mm]">
              <img src={national.logo} alt="" className="size-[11mm] shrink-0 object-contain" />
              <div className="min-w-0">
                <p className="text-[11pt] leading-tight font-semibold text-ink [font-family:var(--font-display)]">
                  {tx(national.name, locale)}
                </p>
                <p className="mt-[0.6mm] text-[8.5pt] leading-tight text-ink">
                  {national.years} · {national.apps} {tx(playing.honours[0].label, locale)}
                </p>
                <p className="mt-[0.4mm] text-[8pt] leading-tight text-muted-foreground">{tx(national.note, locale)}</p>
              </div>
            </div>
            <ul className="mt-[4mm] grid grid-cols-3 gap-x-[4mm]">
              {playing.honours.slice(1).map((honour) => (
                <li key={honour.figure} className="min-w-0">
                  <p className="text-[15pt] leading-none font-semibold text-ink [font-family:var(--font-display)]">
                    {honour.figure}
                  </p>
                  <p className="mt-[1mm] text-[7.6pt] leading-tight text-muted-foreground">{tx(honour.label, locale)}</p>
                </li>
              ))}
            </ul>
          </Section>
        </main>
      </div>
    </div>
  );
}
