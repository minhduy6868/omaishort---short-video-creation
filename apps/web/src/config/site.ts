/**
 * Central site configuration for omaishort landing page & web portal mode.
 * Flexible domain resolution, desktop download URL, and SEO options.
 */

const LOCAL_HOSTS = new Set(["localhost", "127.0.0.1", "[::1]", "0.0.0.0"]);

export const SITE_CONFIG = {
  /** Default fallback domain if env vars are missing */
  defaultDomain: "https://omaishort.ourvibe.tech",

  /** Official Windows portable Desktop Tool download URL */
  desktopDownloadUrl:
    (import.meta.env.VITE_DESKTOP_DOWNLOAD_URL as string | undefined) ||
    "https://github.com/minhduy6868/omaishort---short-video-creation/releases/latest/download/omaishort-win-x64.zip",

  /** GitHub Releases page for all desktop versions */
  releasesUrl: "https://github.com/minhduy6868/omaishort---short-video-creation/releases",

  /** Resolves current site URL from env vars or fallback */
  get siteUrl(): string {
    const envUrl =
      import.meta.env.VITE_SITE_URL ||
      (import.meta as any).env?.NEXT_PUBLIC_SITE_URL;
    return (envUrl || this.defaultDomain).replace(/\/$/, "");
  },

  /**
   * True when running on the public Web Portal (stats, plans, billing, download).
   * False when running locally (Desktop Tool / Vite dev on localhost/127.0.0.1).
   */
  get isWebPortal(): boolean {
    // Public hosts always remain a portal, even if a build variable is misconfigured.
    if (typeof window === "undefined" || !LOCAL_HOSTS.has(window.location.hostname.toLowerCase())) return true;
    const raw = (import.meta.env.VITE_WEB_PORTAL_ONLY as string | undefined)?.trim().toLowerCase();
    return raw === "1" || raw === "true" || raw === "yes";
  },

  /**
   * Flag indicating whether canonical URLs and hreflang tags should be emitted.
   * If domain is an unconfirmed placeholder on staging/preview, set VITE_ENABLE_CANONICAL=false.
   */
  get enableCanonical(): boolean {
    return import.meta.env.VITE_ENABLE_CANONICAL !== "false";
  },

  defaultOgImage: "/og-image.png",
};
