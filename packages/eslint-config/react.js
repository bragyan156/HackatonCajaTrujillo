import globals from 'globals'
import reactHooks from 'eslint-plugin-react-hooks'
import { base } from './base.js'

/** Flat config for React (browser) packages. */
export const react = [
  ...base,
  {
    languageOptions: { globals: { ...globals.browser } },
    plugins: { 'react-hooks': reactHooks },
    rules: {
      'react-hooks/rules-of-hooks': 'error',
      'react-hooks/exhaustive-deps': 'warn',
    },
  },
]

export default react
