interface MenuItem {
  path: string
  label: string
  adminOnly?: boolean
}

interface MenuGroup {
  label: string
  items: MenuItem[]
}

export const MENU: MenuGroup[] = [
  {
    label: '總覽',
    items: [
      { path: '/calendar', label: '行事曆' },
      { path: '/reports', label: '統計報表' },
      { path: '/exports', label: '查詢匯出' },
    ],
  },
  {
    label: '作業',
    items: [
      { path: '/shipping-orders', label: '發貨單' },
      { path: '/customs', label: '關務' },
      { path: '/containers', label: '貨櫃安排' },
    ],
  },
  {
    label: '主檔',
    items: [
      { path: '/customers', label: '客戶維護' },
      { path: '/parts', label: '料號維護' },
      { path: '/carriers', label: '物流業者維護' },
    ],
  },
  {
    label: '系統',
    items: [
      { path: '/settings', label: '設定' },
      { path: '/admin', label: '後台', adminOnly: true },
    ],
  },
]

export function findPageName(path: string): string | undefined {
  return MENU.flatMap((group) => group.items).find(
    (item) => path === item.path || path.startsWith(`${item.path}/`),
  )?.label
}
