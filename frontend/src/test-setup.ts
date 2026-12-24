import '@testing-library/jest-dom/vitest'

// Node 25+ defines its own experimental `localStorage` global, which is undefined unless Node is given a storage file,
// and it shadows jsdom's. Tests get a plain in-memory Storage instead (browsers are unaffected).
if (typeof window !== 'undefined' && !window.localStorage) {
  const mem = new Map<string, string>()
  const storage: Storage = {
    get length() { return mem.size },
    clear: () => mem.clear(),
    getItem: (k) => mem.get(k) ?? null,
    key: (i) => [...mem.keys()][i] ?? null,
    removeItem: (k) => { mem.delete(k) },
    setItem: (k, v) => { mem.set(k, String(v)) },
  }
  Object.defineProperty(window, 'localStorage', { value: storage, configurable: true })
}

// Screens other than the landing load on demand (React.lazy), which a slow CI runner can take more than the default
// 1 s to resolve; findBy and waitFor wait up to 5 s instead.
import { configure } from '@testing-library/react'
configure({ asyncUtilTimeout: 5000 })
