import { useEffect } from 'react'

/** Each page names itself in the tab and in search results: "<title> · CrashLens" plus a one-sentence description. */
export function usePageMeta(title: string, description: string): void {
  useEffect(() => {
    document.title = title === 'CrashLens' ? 'CrashLens: dashcam footage, quantified' : `${title} · CrashLens`
    let tag = document.querySelector<HTMLMetaElement>('meta[name="description"]')
    if (!tag) {
      tag = document.createElement('meta')
      tag.name = 'description'
      document.head.appendChild(tag)
    }
    tag.content = description
  }, [title, description])
}
