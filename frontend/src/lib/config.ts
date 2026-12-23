import brandConfig from '@root/atelier.config.json'

export const APP_CONFIG = {
  appName: brandConfig.appName,
  tagline: brandConfig.tagline,
  defaultCurrency: brandConfig.defaultCurrency,
  supportedLanguages: brandConfig.supportedLanguages,
} as const
