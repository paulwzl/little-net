import { request } from './client'

// 年份還沒輸入完時，日期欄位的值是 0002 年之類的日期
const isCompleteDate = (date: string) => date >= '1000'

export type AuditedEntity = 'users' | 'user_sessions'

export interface AuditLog {
  id: number
  created_at: string
  username: string | null
  display_name: string | null
  session_id: number | null
  device_label: string | null
  ip_address: string | null
  entity_type: AuditedEntity
  message: string
  changes: Record<string, { old: string | null; new: string | null }>
}

export interface AuditLogFilters {
  search: string
  entityType: '' | AuditedEntity
  dateFrom: string
  dateTo: string
  page: number
}

export async function listAuditLogs(
  filters: AuditLogFilters,
): Promise<{ items: AuditLog[]; total: number }> {
  const query = new URLSearchParams({ page: String(filters.page) })
  if (filters.search) query.set('search', filters.search)
  if (filters.entityType) query.set('entity_type', filters.entityType)
  if (isCompleteDate(filters.dateFrom)) query.set('date_from', filters.dateFrom)
  if (isCompleteDate(filters.dateTo)) query.set('date_to', filters.dateTo)
  const response = await request(`/audit-logs?${query}`, 'GET')
  return (await response.json()) as { items: AuditLog[]; total: number }
}
