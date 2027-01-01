const PAGE_SIZE = 50

interface PagerProps {
  page: number
  total: number
  onChange: (page: number) => void
}

export function Pager({ page, total, onChange }: PagerProps) {
  const pageCount = Math.max(1, Math.ceil(total / PAGE_SIZE))
  if (pageCount === 1 && page === 1) return null

  return (
    <nav className="pager" aria-label="分頁">
      <button
        type="button"
        className="button"
        disabled={page === 1}
        onClick={() => onChange(Math.min(page - 1, pageCount))}
      >
        上一頁
      </button>
      <span>
        第 {page} 頁，共 {pageCount} 頁
      </span>
      <button
        type="button"
        className="button"
        disabled={page >= pageCount}
        onClick={() => onChange(page + 1)}
      >
        下一頁
      </button>
    </nav>
  )
}
