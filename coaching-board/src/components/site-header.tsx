import Link from "next/link";
import { LanguageMenu } from "./language-menu";
import { tx, type Locale } from "../content/i18n";
import { site } from "../content/profile";
import { ui } from "../content/ui";

export function SiteHeader({ locale }: { locale: Locale }) {
  return (
    <div className="no-print sticky top-0 z-50 border-b border-line bg-white/95 text-foreground backdrop-blur-md">
      <div className="h-1 bg-gold-deep" />
      <a
        href="#content"
        className="sr-only focus:not-sr-only focus:absolute focus:top-3 focus:left-4 focus:z-50 focus:rounded-md focus:bg-ink focus:px-3 focus:py-2 focus:text-sm focus:text-white"
      >
        {tx(ui.skip, locale)}
      </a>
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-4 px-4 sm:px-6">
        <Link href={`/${locale}`} className="flex min-w-0 items-center gap-3">
          <span className="grid size-10 shrink-0 place-items-center rounded-md bg-ink font-heading text-lg leading-none tracking-wide text-white">
            {site.initials}
          </span>
          <span className="min-w-0">
            <span className="block truncate font-heading text-[1.35rem] leading-none tracking-wide text-ink uppercase">
              {site.name}
            </span>
            <span className="mt-1 block truncate text-[11px] tracking-[0.14em] text-muted-foreground uppercase">
              {tx(site.role, locale)}
            </span>
          </span>
        </Link>
        <div className="flex items-center gap-4">
          <a href="#contact" className="hidden text-sm text-foreground hover:text-gold-deep sm:inline">
            {tx(ui.getInTouch, locale)}
          </a>
          <LanguageMenu locale={locale} label={tx(ui.language, locale)} />
        </div>
      </div>
    </div>
  );
}
