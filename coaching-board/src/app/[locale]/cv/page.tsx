import type { Metadata } from "next";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import QRCode from "qrcode";
import { CvPrint } from "../../../components/cv-print";
import { PrintButton } from "../../../components/print-button";
import { tx } from "../../../content/i18n";
import { career, contact, heroFacts, playing, profile, site } from "../../../content/profile";
import { ui } from "../../../content/ui";
import { monthYear, timeInRole } from "../../../lib/format";
import { readLocale, type LocaleParams } from "../../../lib/params";

export async function generateMetadata({ params }: LocaleParams): Promise<Metadata> {
  const locale = await readLocale(params);
  const title = "Nocerino CV";
  const description = tx(site.lede, locale);
  return {
    title,
    description,
    openGraph: { title, description, siteName: title },
    twitter: { title, description },
  };
}

export default async function CvPage({ params }: LocaleParams) {
  const locale = await readLocale(params);
  const { email, phone, linkedin, representation } = site.contact;
  const contactLine = [email, phone, representation].filter(Boolean);
  const qr = linkedin
    ? await QRCode.toString(linkedin, { type: "svg", margin: 0, errorCorrectionLevel: "M", color: { dark: "#111111", light: "#ffffff" } })
    : "";
  const linkedinText = linkedin.replace(/^https?:\/\/(www\.)?/, "").replace(/\/$/, "");

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6 print:max-w-none print:p-0">
      <div className="no-print mb-8 flex items-center justify-between gap-4">
        <Link
          href={`/${locale}`}
          className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="size-4" aria-hidden="true" />
          {tx(ui.backToSite, locale)}
        </Link>
        <PrintButton label={tx(ui.print, locale)} />
      </div>

      <article className="cv-sheet print:hidden rounded-2xl border border-line bg-card p-7 sm:p-10">
        <header className="flex items-start justify-between gap-6">
          <div className="min-w-0">
            <p className="text-[11px] font-medium tracking-[0.18em] text-gold-deep uppercase">
              {tx(site.kicker, locale)}
            </p>
            <h1 className="mt-2 text-4xl leading-tight sm:text-5xl">{site.name}</h1>
            <p className="mt-1 text-lg text-muted-foreground">{tx(site.role, locale)}</p>
            <p className="mt-4 text-[15px] leading-relaxed">
              {tx(site.lede, locale)}
            </p>
            {contactLine.length > 0 ? (
              <p className="mt-2 text-sm text-muted-foreground">{contactLine.join(" · ")}</p>
            ) : null}
          </div>
          {linkedin ? (
            <a href={linkedin} className="block shrink-0 text-center no-underline">
              <span
                aria-hidden="true"
                className="mx-auto block size-24 [&>svg]:size-full"
                dangerouslySetInnerHTML={{ __html: qr }}
              />
              <span className="mt-1 block text-[11px] font-medium text-foreground">
                {tx(contact.linkedinLabel, locale)}
              </span>
              <span className="block max-w-28 text-[9px] leading-tight break-all text-muted-foreground">
                {linkedinText}
              </span>
            </a>
          ) : null}
        </header>

        <div className="mt-3 space-y-3 text-[15px] leading-relaxed text-muted-foreground">
          <p>{tx(profile.paragraphs[0], locale)}</p>
          <p className="">{tx(profile.paragraphs[1], locale)}</p>
        </div>

        <dl className="mt-6 grid gap-x-8 gap-y-2 border-y border-line py-4 text-sm sm:grid-cols-2">
          {profile.facts
            .filter((fact) => fact.label.en === "Languages")
            .map((fact) => (
              <div key={fact.label.en} className="flex gap-2 sm:col-span-2">
                <dt className="shrink-0 text-muted-foreground">{tx(fact.label, locale)}:</dt>
                <dd>{tx(fact.value, locale)}</dd>
              </div>
            ))}
          {heroFacts.map((fact) => (
            <div key={fact.label.en} className="flex gap-2">
              <dt className="shrink-0 text-muted-foreground">{tx(fact.label, locale)}:</dt>
              <dd>{tx(fact.value, locale)}</dd>
            </div>
          ))}
          {profile.facts
            .filter((fact) => fact.label.en !== "Licences" && fact.label.en !== "Languages")
            .map((fact) => (
              <div key={fact.label.en} className="flex gap-2">
                <dt className="shrink-0 text-muted-foreground">{tx(fact.label, locale)}:</dt>
                <dd>{tx(fact.value, locale)}</dd>
              </div>
            ))}
        </dl>

        <h2 className="mt-8 text-2xl">{tx(career.title, locale)}</h2>
        <ol className="mt-4 space-y-4">
          {career.entries.map((entry) => (
            <li
              key={entry.club}
              className="grid gap-1 sm:grid-cols-[11rem_1fr] sm:gap-4"
            >
              <p className="text-[12px] tracking-wide text-muted-foreground uppercase">
                {monthYear(entry.start, locale)} —{" "}
                {entry.end ? monthYear(entry.end, locale) : tx(ui.present, locale)}
                {entry.end ? (
                  <span className="block normal-case">
                    {entry.span
                      ? tx(entry.span, locale)
                      : timeInRole(entry.start, entry.end, locale)}
                  </span>
                ) : null}
              </p>
              <div>
                <h3 className="flex items-center gap-2 text-lg leading-snug">
                  <img src={entry.logo} alt="" className="size-6 object-contain" />
                  {entry.club}
                </h3>
                <p className="text-sm">
                  {tx(entry.role, locale)}
                  <span className="text-muted-foreground"> · {tx(entry.place, locale)}</span>
                </p>
                <p className="mt-0.5 text-sm text-muted-foreground">
                  {tx(entry.note, locale)}
                </p>
              </div>
            </li>
          ))}
        </ol>

        <h2 className="mt-8 text-2xl">{tx(playing.title, locale)}</h2>
        <p className="mt-2 text-sm text-muted-foreground">
          {tx(playing.intro, locale)}
        </p>
        <div className="mt-3 flex items-center gap-3 rounded-lg border border-line px-3 py-2">
          <img src={playing.national.logo} alt="" className="size-9 shrink-0 object-contain" />
          <p className="text-sm">
            <span className="font-medium">{tx(playing.national.name, locale)}</span>{" "}
            <span className="text-muted-foreground">
              {playing.national.years} · {playing.national.apps} {tx(playing.honours[0].label, locale)}
              <span className="block">{tx(playing.national.note, locale)}</span>
            </span>
          </p>
        </div>
        <ul className="mt-3 grid gap-x-8 gap-y-1 text-sm sm:grid-cols-2">
          {playing.honours.slice(1).map((honour) => (
            <li key={honour.figure}>
              <span className="font-medium">{honour.figure}</span>{" "}
              <span className="text-muted-foreground">{tx(honour.label, locale)}</span>
            </li>
          ))}
        </ul>
        <ul className="mt-4 grid grid-cols-2 gap-x-6 gap-y-2 text-sm">
          {playing.clubs.map((club) => (
            <li key={`${club.name}-${club.years}`} className="flex items-center gap-2">
              <img src={club.logo} alt="" className="size-6 shrink-0 object-contain" />
              <span className="">
                {club.name}{" "}
                <span className="text-muted-foreground">
                  {club.years} · {club.apps}
                </span>
              </span>
            </li>
          ))}
        </ul>
        <p className="mt-2 text-xs text-muted-foreground">{tx(playing.appsNote, locale)}</p>
      </article>
      <CvPrint locale={locale} qr={qr} />
    </div>
  );
}
