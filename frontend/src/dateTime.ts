const SYSTEM_TIME_ZONE = 'Asia/Taipei'

const formatter = new Intl.DateTimeFormat('zh-TW', {
  timeZone: SYSTEM_TIME_ZONE,
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
})

export function formatDateTime(utcTime: string): string {
  return formatter.format(new Date(utcTime))
}
