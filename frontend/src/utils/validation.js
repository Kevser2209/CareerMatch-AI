export function cleanUrl(value) {
  const text = value.trim()
  if (!text) return ''
  if (text.length > 300) return null
  try {
    const url = new URL(text)
    if (url.protocol !== 'http:' && url.protocol !== 'https:') return null
    return url.toString()
  } catch {
    return null
  }
}

export function clampLabel(value, max = 120) {
  return value.replace(/\s+/g, ' ').trim().slice(0, max)
}
