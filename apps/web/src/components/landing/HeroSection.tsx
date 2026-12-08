import { useTranslation } from 'react-i18next';
import { SITE_CONFIG } from '../../config/site';

export function HeroSection() {
  const { t } = useTranslation('landing');

  return (
    <section id="hero" className="hero" aria-labelledby="hero-title">
      <div className="hero-inner-wrap">
        <div className="hero-copy-center">
          <p className="hero-kicker-text">{t('hero.kicker')}</p>
          <h1 id="hero-title" className="hero-title">{t('hero.title')}</h1>
          <p className="hero-subtitle">{t('hero.subtitle')}</p>
          <div className="hero-actions">
            <a href={SITE_CONFIG.desktopDownloadUrl} className="btn btn-primary btn-lg" rel="noopener noreferrer">
              {t('hero.download')}
            </a>
            <a href="#demo" className="btn btn-secondary btn-lg">{t('hero.cta_secondary')}</a>
          </div>
          <p className="hero-local-note">{t('hero.local_note')}</p>
        </div>
        <div className="hero-preview">
          <video
            className="hero-preview-video"
            controls
            playsInline
            preload="none"
            poster="/demo/knowledge-history.jpg"
            aria-label={t('hero.preview_label')}
          >
            <source src="/demo/knowledge-history.mp4" type="video/mp4" />
          </video>
        </div>
      </div>
    </section>
  );
}
