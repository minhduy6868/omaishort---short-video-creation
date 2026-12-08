import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import { readSupportContact } from '../../api';
import { SUPPORTED_LANGS, type SupportedLang } from '../../i18n';
import { LanguageSwitcher } from './LanguageSwitcher';

export function Footer() {
  const { t, i18n } = useTranslation();
  const lang = SUPPORTED_LANGS.includes(i18n.language as SupportedLang) ? i18n.language : 'en';
  const year = new Date().getFullYear();
  const [contact, setContact] = useState<{ support_email?: string | null; support_zalo_url?: string | null }>({});

  useEffect(() => {
    void readSupportContact()
      .then(setContact)
      .catch(() => undefined);
  }, []);

  return (
    <footer className="site-footer" role="contentinfo">
      <div className="footer-inner">
        <div className="footer-brand">
          <Link to={`/${lang}`} className="footer-logo">
            omaishort
          </Link>
          <p className="footer-tagline">{t('footer.tagline')}</p>
        </div>

        <div className="footer-links">
          <div className="footer-col">
            <h4>{t('footer.product')}</h4>
            <ul>
              <li><Link to="/account">{t('footer.studio')}</Link></li>
              <li><a href={`/${lang}#features`}>{t('nav.features')}</a></li>
              <li><a href={`/${lang}#demo`}>{t('nav.demo')}</a></li>
            </ul>
          </div>
          <div className="footer-col">
            <h4>{t('footer.resources')}</h4>
            <ul>
              <li><a href="https://github.com/minhduy6868/omaishort---short-video-creation" target="_blank" rel="noopener noreferrer">{t('footer.github')}</a></li>
              <li><a href="https://github.com/minhduy6868/omaishort---short-video-creation/tree/main/docs" target="_blank" rel="noopener noreferrer">{t('footer.documentation')}</a></li>
              <li><Link to="/support">Support</Link></li>
              {contact.support_email ? (
                <li><a href={`mailto:${contact.support_email}`}>{contact.support_email}</a></li>
              ) : null}
              {contact.support_zalo_url ? (
                <li><a href={contact.support_zalo_url} target="_blank" rel="noopener noreferrer">Zalo</a></li>
              ) : null}
            </ul>
          </div>
          <div className="footer-col">
            <h4>{t('footer.legal')}</h4>
            <ul>
              <li><Link to={`/${lang}/privacy`}>{t('footer.privacy')}</Link></li>
              <li><Link to={`/${lang}/terms`}>{t('footer.terms')}</Link></li>
              <li><Link to={`/${lang}/cookies`}>{t('footer.cookies')}</Link></li>
            </ul>
          </div>
        </div>

        <div className="footer-bottom">
          <p>{t('footer.copyright', { year })}</p>
          <LanguageSwitcher />
        </div>
      </div>
    </footer>
  );
}
