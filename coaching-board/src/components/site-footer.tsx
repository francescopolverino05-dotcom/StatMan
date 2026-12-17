import { site } from "../content/profile";

export function SiteFooter() {
  return (
    <footer className="no-print border-t border-line bg-background">
      <div className="mx-auto flex max-w-6xl flex-col gap-3 px-4 py-8 text-[13px] text-muted-foreground sm:flex-row sm:items-start sm:justify-between sm:px-6">
        <div>
          <p className="font-heading text-base text-foreground">{site.name}</p>
        </div>
        <div className="sm:text-right">
          <p>© {new Date().getFullYear()} {site.name}</p>
        </div>
      </div>
    </footer>
  );
}
