type NamePattern = [name: string, pattern: RegExp]

// 順序不可任意調換：Edge 的內容也包含 Chrome，Chrome 也包含 Safari，Android 也包含 Linux
const SYSTEMS: NamePattern[] = [
  ['iPhone', /iPhone/],
  ['iPad', /iPad/],
  ['Android', /Android/],
  ['Windows', /Windows/],
  ['Mac', /Macintosh/],
  ['Linux', /Linux/],
]
const BROWSERS: NamePattern[] = [
  ['Edge', /Edg/],
  ['Samsung Internet', /SamsungBrowser/],
  ['Firefox', /Firefox|FxiOS/],
  ['Chrome', /Chrome|CriOS/],
  ['Safari', /Safari/],
]

export function deviceName(userAgent: string | null): string {
  const names = [findName(SYSTEMS, userAgent), findName(BROWSERS, userAgent)].filter(Boolean)
  return names.join('・') || '無法辨識的裝置'
}

function findName(patterns: NamePattern[], userAgent: string | null): string | undefined {
  return patterns.find(([, pattern]) => pattern.test(userAgent ?? ''))?.[0]
}
