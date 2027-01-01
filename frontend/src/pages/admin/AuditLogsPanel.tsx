import { useCallback, useState } from 'react'
import {
  type AuditedEntity,
  type AuditLog,
  type AuditLogFilters,
  listAuditLogs,
} from '../../api/auditLogs'
import { Pager } from '../../components/Pager'
import { formatDateTime } from '../../dateTime'
import { deviceName } from '../../deviceName'
import { useList } from './useList'

const TYPING_DELAY_MS = 300
const NO_FILTERS: AuditLogFilters = {
  search: '',
  entityType: '',
  dateFrom: '',
  dateTo: '',
  page: 1,
}

const CATEGORY_LABELS: Record<AuditedEntity, string> = {
  users: '帳號管理',
  user_sessions: '登入與登出',
}
const FIELD_LABELS: Record<string, string> = { display_name: '姓名' }

export function AuditLogsPanel() {
  const [filters, setFilters] = useState(NO_FILTERS)
  const load = useCallback(() => listAuditLogs(filters), [filters])
  const isTyping = Boolean(filters.search || filters.dateFrom || filters.dateTo)
  const { items: logs, total, errorMessage } = useList(load, isTyping ? TYPING_DELAY_MS : 0)

  const changeFilter = (change: Partial<AuditLogFilters>) =>
    setFilters({ ...filters, ...change, page: 1 })

  return (
    <>
      <div className="card admin-toolbar">
        <div className="field">
          <label htmlFor="audit-search">搜尋操作人、內容或 IP</label>
          <input
            id="audit-search"
            type="search"
            maxLength={100}
            value={filters.search}
            onChange={(event) => changeFilter({ search: event.target.value })}
          />
        </div>
        <div className="field">
          <label htmlFor="audit-category">類別</label>
          <select
            id="audit-category"
            value={filters.entityType}
            onChange={(event) =>
              changeFilter({ entityType: event.target.value as AuditLogFilters['entityType'] })
            }
          >
            <option value="">全部</option>
            {Object.entries(CATEGORY_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="audit-date-from">開始日期</label>
          <input
            id="audit-date-from"
            type="date"
            min="2000-01-01"
            max="2999-12-31"
            value={filters.dateFrom}
            onChange={(event) => changeFilter({ dateFrom: event.target.value })}
          />
        </div>
        <div className="field">
          <label htmlFor="audit-date-to">結束日期</label>
          <input
            id="audit-date-to"
            type="date"
            min="2000-01-01"
            max="2999-12-31"
            value={filters.dateTo}
            onChange={(event) => changeFilter({ dateTo: event.target.value })}
          />
        </div>
        <button type="button" className="button" onClick={() => setFilters(NO_FILTERS)}>
          清除條件
        </button>
      </div>
      <section className="card">
        <p className="form-error" role="alert">
          {errorMessage}
        </p>
        {!logs && !errorMessage && <p>載入中…</p>}
        {!errorMessage && logs?.length === 0 && <p>沒有符合條件的紀錄</p>}
        {!errorMessage && logs && logs.length > 0 && (
          <table className="admin-table audit-log-table">
            <thead>
              <tr>
                <th>時間</th>
                <th>操作人</th>
                <th>類別</th>
                <th>內容</th>
                <th>裝置</th>
                <th>IP 位址</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((log) => (
                <tr key={log.id}>
                  <td data-label="時間">{formatDateTime(log.created_at)}</td>
                  <td data-label="操作人">{operatorName(log)}</td>
                  <td data-label="類別">{CATEGORY_LABELS[log.entity_type]}</td>
                  <td data-label="內容">
                    <div>
                      {log.message}
                      {Object.entries(log.changes).map(([field, change]) => (
                        <div key={field} className="admin-muted">
                          {FIELD_LABELS[field] ?? field}：{change.old ?? '空白'} 改為{' '}
                          {change.new ?? '空白'}
                        </div>
                      ))}
                    </div>
                  </td>
                  <td data-label="裝置">
                    <div>
                      {log.ip_address || log.device_label ? deviceName(log.device_label) : '未記錄'}
                      {log.session_id && (
                        <div className="admin-muted">登入編號 {log.session_id}</div>
                      )}
                    </div>
                  </td>
                  <td data-label="IP 位址">{log.ip_address ?? '未記錄'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        {!errorMessage && (
          <Pager
            page={filters.page}
            total={total}
            onChange={(page) => setFilters({ ...filters, page })}
          />
        )}
        <p className="hint">操作紀錄會全部保留，不能修改或刪除。</p>
      </section>
    </>
  )
}

function operatorName(log: AuditLog): string {
  if (log.username) return `${log.display_name}（${log.username}）`
  return log.entity_type === 'user_sessions' ? '未登入' : '系統'
}
