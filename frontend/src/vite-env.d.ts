/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** '1' in the public static build: no API (samples come from public/samples/ only). */
  readonly VITE_STATIC?: string
}
