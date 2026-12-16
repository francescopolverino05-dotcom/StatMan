import Image from "next/image";
import Link from "next/link";
import { ArrowUpRight, FileText } from "lucide-react";
import { SectionHeading } from "../../components/section-heading";
import { tx, type Locale } from "../../content/i18n";
import { career, contact, heroFacts, playing, profile, site } from "../../content/profile";
import { ui } from "../../content/ui";
import { monthYear, timeInRole } from "../../lib/format";
import { readLocale, type LocaleParams } from "../../lib/params";

export default async function ProfilePage({ params }: LocaleParams) {
  const locale = await readLocale(params);

  return (
    <>
      <Hero locale={locale} />

      <section id="profile" className="border-b border-line">
        <div className="mx-auto grid max-w-6xl gap-12 px-4 py-16 sm:px-6 sm:py-20 lg:grid-cols-[1fr_280px]">
          <div>
            <SectionHeading kicker={tx(profile.kicker, locale)} title={tx(profile.title, locale)} />
            <div className="mt-8 max-w-2xl space-y-4 text-[16px] leading-relaxed text-muted-foreground">
              {profile.paragraphs.map((paragraph) => (
                <p key={paragraph.en}>{tx(paragraph, locale)}</p>
              ))}
            </div>
          </div>
          <dl className="grid content-start gap-px self-start overflow-hidden rounded-xl border border-line bg-line sm:grid-cols-2 lg:grid-cols-1">
            {profile.facts.map((fact) => (
              <div key={fact.label.en} className="bg-card px-5 py-4">
                <dt className="text-[10px] font-medium tracking-[0.16em] text-gold-deep uppercase">
                  {tx(fact.label, locale)}
                </dt>
                <dd className="mt-1.5 text-sm leading-snug text-foreground">{tx(fact.value, locale)}</dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      <section id="career" className="border-b border-line">
        <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-20">
          <SectionHeading
            kicker={tx(career.kicker, locale)}
            title={tx(career.title, locale)}
            intro={tx(career.intro, locale)}
          />
          <ol className="mt-12 max-w-3xl">
            {career.entries.map((entry, index) => {
              const today = new Date().toISOString().slice(0, 10);
              const current = !entry.end;
              return (
                <li key={entry.club} className="grid grid-cols-[7.5rem_1fr] gap-4 sm:grid-cols-[11rem_1fr]">
                  <p className="pt-1 text-right text-[12px] leading-relaxed tracking-wide text-muted-foreground uppercase">
                    {monthYear(entry.start, locale)}
                    <span className="mt-1 block">
                      {entry.end ? monthYear(entry.end, locale) : tx(ui.present, locale)}
                    </span>
                  </p>
                  <div className={`relative pb-10 pl-6 ${index === career.entries.length - 1 ? "pb-0" : ""}`}>
                    {index !== career.entries.length - 1 ? (
                      <span className="absolute top-2 bottom-0 left-0 w-px bg-line" aria-hidden="true" />
                    ) : null}
                    <span
                      className={`absolute top-1.5 left-0 size-2.5 -translate-x-1/2 rounded-full ${
                        current ? "bg-gold-deep" : "border-2 border-gold-deep bg-background"
                      }`}
                      aria-hidden="true"
                    />
                    <p className="font-heading text-xl leading-none tracking-wide text-gold-deep uppercase">
                      {entry.span
                        ? tx(entry.span, locale)
                        : timeInRole(entry.start, entry.end ?? today, locale)}
                    </p>
                    <h3 className="mt-2 flex items-center gap-3 text-2xl leading-none tracking-wide text-foreground uppercase">
                      <span
                        className={`flex size-11 shrink-0 items-center justify-center ${
                          entry.plate === "dark" ? "rounded-md bg-ink p-1" : ""
                        }`}
                      >
                        <img src={entry.logo} alt="" className="size-9 object-contain" />
                      </span>
                      {entry.club}
                    </h3>
                    <p className="mt-2 text-sm text-foreground">
                      {tx(entry.role, locale)}
                      <span className="text-muted-foreground"> · {tx(entry.place, locale)}</span>
                    </p>
                    <p className="mt-2 max-w-xl text-sm leading-relaxed text-muted-foreground">
                      {tx(entry.note, locale)}
                    </p>
                  </div>
                </li>
              );
            })}
          </ol>
        </div>
      </section>

      <section id="playing" className="border-b border-line">
        <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-20">
          <SectionHeading
            kicker={tx(playing.kicker, locale)}
            title={tx(playing.title, locale)}
            intro={tx(playing.intro, locale)}
          />
          <dl className="mt-10 grid grid-cols-2 gap-px overflow-hidden rounded-xl border border-line bg-line lg:grid-cols-4">
            {playing.honours.map((honour) => (
              <div key={honour.figure} className="bg-card px-5 py-6">
                <dt className="font-heading text-4xl text-foreground">{honour.figure}</dt>
                <dd className="mt-2 text-sm leading-snug text-muted-foreground">
                  {tx(honour.label, locale)}
                </dd>
              </div>
            ))}
          </dl>
          <div className="mt-10 flex items-center gap-4 rounded-xl border border-line bg-card px-5 py-4">
            <img src={playing.national.logo} alt="" className="size-14 shrink-0 object-contain" />
            <div className="min-w-0">
              <p className="text-lg leading-tight text-foreground">{tx(playing.national.name, locale)}</p>
              <p className="mt-1 text-sm text-muted-foreground">
                {playing.national.years} · {playing.national.apps} {tx(playing.honours[0].label, locale)}
              </p>
              <p className="text-sm text-muted-foreground">{tx(playing.national.note, locale)}</p>
            </div>
          </div>
          <h3 className="mt-10 text-[11px] font-medium tracking-[0.16em] text-gold-deep uppercase [font-family:var(--font-sans)]">
            {tx(playing.clubsLabel, locale)}
          </h3>
          <ul className="mt-6 grid grid-cols-2 gap-x-4 gap-y-5 sm:grid-cols-4 lg:grid-cols-7">
            {playing.clubs.map((club) => (
              <li key={`${club.name}-${club.years}`} className="min-w-0 text-center">
                <span className="mx-auto flex size-14 items-center justify-center">
                  <img src={club.logo} alt="" className="max-h-12 max-w-12 object-contain" />
                </span>
                <p className="mt-2 text-sm leading-tight text-foreground">{club.name}</p>
                <p className="mt-0.5 text-[11px] text-muted-foreground">
                  {club.years}
                  <span className="text-foreground/80"> · {club.apps}</span>
                </p>
              </li>
            ))}
          </ul>
          <p className="mt-4 text-xs text-muted-foreground">{tx(playing.appsNote, locale)}</p>
        </div>
      </section>

      <ContactSection locale={locale} />
    </>
  );
}

function Hero({ locale }: { locale: Locale }) {
  return (
    <section className="bg-ink text-white">
      <div className="mx-auto grid max-w-6xl items-center gap-8 px-4 py-12 sm:px-6 sm:py-16 lg:grid-cols-[minmax(0,1fr)_34rem] lg:gap-10">
        <div>
          <p className="rise text-[11px] font-medium tracking-[0.18em] text-gold uppercase">
            {tx(site.kicker, locale)}
          </p>
          <h1 className="rise rise-2 mt-4 text-6xl sm:text-7xl">{site.name}</h1>
          <p className="rise rise-2 mt-5 max-w-xl text-[17px] leading-relaxed text-white/80">
            {tx(site.lede, locale)}
          </p>
        </div>
        <div className="rise rise-3 flex overflow-hidden rounded-2xl bg-white/[0.07] ring-1 ring-white/15">
          {site.photo ? (
            <Image
              src={site.photo}
              alt={site.name}
              width={560}
              height={700}
              priority
              className="aspect-[4/5] w-32 shrink-0 object-cover object-top sm:w-56"
            />
          ) : null}
          <dl className="flex min-w-0 flex-1 flex-col divide-y divide-white/12">
            {heroFacts.map((fact) => (
              <div key={fact.label.en} className="flex flex-1 flex-col justify-center px-4 py-3 sm:px-5">
                <dt className="text-[10px] font-medium tracking-[0.16em] text-gold uppercase">
                  {tx(fact.label, locale)}
                </dt>
                <dd className="mt-1 text-sm leading-snug text-white/90">{tx(fact.value, locale)}</dd>
              </div>
            ))}
          </dl>
        </div>
      </div>
    </section>
  );
}

function ContactSection({ locale }: { locale: Locale }) {
  const { linkedin } = site.contact;

  return (
    <section id="contact" className="bg-ink text-white">
      <div className="mx-auto flex max-w-6xl flex-col gap-8 px-4 py-16 sm:px-6 sm:py-20 lg:flex-row lg:items-end lg:justify-between">
        <div className="max-w-xl">
          <p className="text-[11px] font-medium tracking-[0.18em] text-gold uppercase">
            {tx(contact.kicker, locale)}
          </p>
          <h2 className="mt-2 text-4xl leading-tight sm:text-5xl">{tx(contact.title, locale)}</h2>
          <p className="mt-3 text-[15px] leading-relaxed text-white/70">{tx(contact.body, locale)}</p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          {linkedin ? (
            <a
              href={linkedin}
              className="inline-flex h-12 items-center gap-2 rounded-full bg-white px-5 text-sm font-medium text-ink transition-colors hover:bg-gold"
            >
              {tx(contact.linkedinLabel, locale)}
              <ArrowUpRight className="size-4" aria-hidden="true" />
            </a>
          ) : null}
          <Link
            href={`/${locale}/cv`}
            className="inline-flex h-12 items-center gap-2 rounded-full border border-white/25 px-5 text-sm font-medium text-white transition-colors hover:bg-white/10"
          >
            <FileText className="size-4" aria-hidden="true" />
            {tx(ui.cv, locale)}
          </Link>
        </div>
      </div>
    </section>
  );
}
