# 資料庫 schema 設計

本文件說明正式系統的資料表，依體驗版（`draft/index.html`）實際儲存的資料整理，共 28 張。目前是設計稿，討論定案後，第二階段起依各階段在 `backend/app/models/` 建立，並以 Alembic 產生變更紀錄。

資料庫 schema 以程式碼為準。修改資料表時，請同步更新本文件。

## 設計原則

- **連結主檔**：客戶、料號、產線、業者以編號連結主檔，不直接存文字，改名時不會對不起來。
- **計算結果不儲存**：排程、甘特圖、是否逾期、總數量等，由服務層即時計算。
- **停用而不刪除**：已被使用的主檔改為停用，發貨單改為作廢，保留歷史紀錄。
- **時間**：時間點一律存世界標準時間（UTC），依系統時區顯示。出貨日、截關日等人工填寫的日期只存日期，不換算。
- **附件**：資料庫只存檔案資訊，檔案本身放在附件儲存空間。

已確認的對應關係：

- 一個貨櫃只屬於一張發貨單，一張發貨單可有多個貨櫃。
- 一張發貨單一張 Invoice。
- 一位使用者一個角色，目前預設為系統管理員。

## 資料表一覽

| 分類 | 資料表 | 名稱 | 建立階段 |
|---|---|---|---|
| 帳號權限 | `roles` | 角色 | 第二階段 |
| 帳號權限 | `role_permissions` | 角色權限 | 第二階段 |
| 帳號權限 | `users` | 使用者 | 第二階段 |
| 帳號權限 | `user_sessions` | 登入紀錄 | 第二階段 |
| 帳號權限 | `audit_logs` | 操作紀錄 | 第二階段 |
| 主檔 | `customers` | 客戶 | 第二階段 |
| 主檔 | `customer_destinations` | 收貨地點 | 第二階段 |
| 主檔 | `carriers` | 物流業者 | 第二階段 |
| 主檔 | `production_lines` | 產線 | 第二階段 |
| 主檔 | `parts` | 料號 | 第二階段 |
| 主檔 | `production_line_parts` | 產線可生產料號 | 第二階段 |
| 主檔 | `production_line_capacities` | 產線每日產能 | 第二階段 |
| 主檔 | `zones` | 儲區 | 第二階段 |
| 設定 | `system_settings` | 系統設定 | 第二階段 |
| 發貨單 | `shipping_orders` | 發貨單 | 第三階段 |
| 發貨單 | `shipping_order_lines` | 料號明細 | 第三階段 |
| 生產與倉儲 | `production_records` | 產出紀錄 | 第三階段 |
| 生產與倉儲 | `oqc_inspections` | OQC 檢驗 | 第三階段 |
| 生產與倉儲 | `stock_items` | 儲區庫存 | 第三階段 |
| 生產與倉儲 | `stock_movements` | 庫存異動 | 第三階段 |
| 關務與運輸 | `customs_details` | 關務資料 | 第三階段 |
| 關務與運輸 | `packing_items` | Packing List 明細 | 第三階段 |
| 關務與運輸 | `transports` | 貨櫃與派車 | 第三階段 |
| 附件 | `attachments` | 附件 | 第三階段 |
| 通知與匯入 | `notifications` | 通知紀錄 | 第四階段 |
| 通知與匯入 | `push_devices` | 推播裝置 | 第四階段 |
| 通知與匯入 | `scheduler_runs` | 定時檢查紀錄 | 第四階段 |
| 通知與匯入 | `import_logs` | 匯入紀錄 | 第四階段 |

## 關聯圖

`||` 表示一筆，`|o`、`o|` 表示零或一筆，`o{` 表示零到多筆。線上的文字是連結的欄位。部分資料表會出現在多張圖中，每條關聯只畫一次。

### 發貨單、關務與主檔

```mermaid
erDiagram
  customers["客戶"]
  customer_destinations["收貨地點"]
  carriers["物流業者"]
  parts["料號"]
  shipping_orders["發貨單"]
  shipping_order_lines["料號明細"]
  oqc_inspections["OQC 檢驗"]
  customs_details["關務資料"]
  packing_items["Packing List 明細"]
  transports["貨櫃與派車"]
  attachments["附件"]
  customers ||--o{ customer_destinations : "客戶"
  customers ||--o{ shipping_orders : "客戶"
  customer_destinations |o--o{ shipping_orders : "收貨地點"
  shipping_orders ||--o{ shipping_order_lines : "發貨單"
  parts ||--o{ shipping_order_lines : "料號"
  shipping_orders ||--o{ oqc_inspections : "發貨單"
  shipping_orders ||--o| customs_details : "發貨單"
  carriers |o--o{ customs_details : "物流業者"
  shipping_orders ||--o{ packing_items : "發貨單"
  parts |o--o{ packing_items : "料號"
  shipping_orders ||--o{ transports : "發貨單"
  shipping_orders ||--o{ attachments : "發貨單"
  transports |o--o{ attachments : "貨櫃照片所屬的貨櫃"
  oqc_inspections |o--o{ attachments : "所屬的 OQC 檢驗"
```

### 生產與倉儲

```mermaid
erDiagram
  production_lines["產線"]
  parts["料號"]
  production_line_parts["產線可生產料號"]
  production_line_capacities["產線每日產能"]
  zones["儲區"]
  shipping_orders["發貨單"]
  shipping_order_lines["料號明細"]
  production_records["產出紀錄"]
  stock_items["儲區庫存"]
  stock_movements["庫存異動"]
  production_lines ||--o{ production_line_parts : "產線"
  parts ||--o{ production_line_parts : "料號"
  production_lines ||--o{ production_line_capacities : "產線"
  production_lines ||--o{ shipping_order_lines : "指定產線"
  shipping_order_lines ||--o{ production_records : "發貨單的料號明細"
  production_lines ||--o{ production_records : "實際生產的產線"
  zones ||--o{ stock_items : "所在儲區"
  shipping_orders |o--o{ stock_items : "發貨單"
  production_records |o--o{ stock_items : "來源產出"
  stock_items ||--o{ stock_movements : "庫存"
  zones |o--o{ stock_movements : "來源儲區、目的儲區"
```

### 帳號、設定與通知

```mermaid
erDiagram
  roles["角色"]
  role_permissions["角色權限"]
  users["使用者"]
  user_sessions["登入紀錄"]
  audit_logs["操作紀錄"]
  system_settings["系統設定"]
  shipping_orders["發貨單"]
  stock_movements["庫存異動"]
  transports["貨櫃與派車"]
  attachments["附件"]
  notifications["通知紀錄"]
  push_devices["推播裝置"]
  scheduler_runs["定時檢查紀錄"]
  import_logs["匯入紀錄"]
  roles ||--o{ role_permissions : "角色"
  roles ||--o{ users : "角色"
  users ||--o{ user_sessions : "使用者"
  users |o--o{ audit_logs : "操作人"
  shipping_orders |o--o{ audit_logs : "相關發貨單"
  users |o--o{ system_settings : "最後修改人"
  users |o--o{ shipping_orders : "作廢人"
  users |o--o{ stock_movements : "操作人"
  users |o--o{ attachments : "上傳人"
  users ||--o{ notifications : "收件人"
  shipping_orders |o--o{ notifications : "相關發貨單"
  transports |o--o{ notifications : "相關貨櫃"
  users ||--o{ push_devices : "使用者"
  users |o--o{ import_logs : "匯入人"
```

## 共用欄位

每張資料表都有下列欄位，後面不再重複列出。

| 欄位 | 型別 | 說明 |
|---|---|---|
| `id` | bigint | 主鍵，自動產生 |
| `created_at` | timestamptz | 建立時間 |
| `updated_at` | timestamptz | 最後修改時間；只能新增的資料表不使用 |
| `version` | integer | 版本，每次修改加 1，避免多人同時編輯時互相覆蓋 |

使用 `version` 的資料表：`customers`、`customer_destinations`、`carriers`、`production_lines`、`parts`、`zones`、`system_settings`、`shipping_orders`、`customs_details`、`transports`、`stock_items`。

## 欄位說明

「必填」為「是」的欄位不可空白。

### 帳號權限

#### `roles` 角色

預設角色：倉管、關務、主管、系統管理員。目前預設帳號為系統管理員，擁有所有權限。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `code` | text | 是 | 角色代碼，不可重複 |
| `name` | text | 是 | 角色名稱 |

#### `role_permissions` 角色權限

權限項目依確認後的權限表建立。同一角色的同一權限不可重複。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `role_id` | bigint | 是 | 角色（連結 `roles`） |
| `permission` | text | 是 | 權限代碼 |

#### `users` 使用者

每位使用者一個角色。離職或停用時改為停用，不刪除。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `username` | text | 是 | 帳號，不可重複 |
| `display_name` | text | 是 | 姓名 |
| `password_hash` | text | 是 | 加密後的密碼，不存原始密碼 |
| `role_id` | bigint | 是 | 角色（連結 `roles`） |
| `is_active` | boolean | 是 | 是否啟用 |
| `must_change_password` | boolean | 是 | 下次登入須修改密碼 |
| `failed_login_count` | integer | 是 | 連續登入失敗次數 |
| `locked_until` | timestamptz | 否 | 暫時鎖定到何時 |
| `last_login_at` | timestamptz | 否 | 最後登入時間 |

#### `user_sessions` 登入紀錄

每次登入一筆。登出、停用帳號、重設密碼或裝置遺失時，填入失效時間，該次登入立即失效。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `user_id` | bigint | 是 | 使用者（連結 `users`） |
| `token_hash` | text | 是 | 登入憑證的雜湊值，不可重複，不存原始憑證 |
| `device_label` | text | 否 | 裝置與瀏覽器名稱 |
| `ip_address` | text | 否 | 登入的 IP 位址 |
| `last_seen_at` | timestamptz | 是 | 最後使用時間 |
| `expires_at` | timestamptz | 是 | 到期時間 |
| `revoked_at` | timestamptz | 否 | 失效時間 |

#### `audit_logs` 操作紀錄

全部保留，只能新增，不能修改或刪除。發貨單的「修改紀錄」由此表查詢；`order_id` 在第三階段建立發貨單後才加入。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `user_id` | bigint | 否 | 操作人，系統自動執行時空白（連結 `users`） |
| `order_id` | bigint | 否 | 相關發貨單（連結 `shipping_orders`） |
| `entity_type` | text | 是 | 異動的資料類別 |
| `entity_id` | bigint | 否 | 異動的資料編號 |
| `message` | text | 是 | 操作內容 |
| `changes` | jsonb | 否 | 修改前後的值 |

### 主檔

#### `customers` 客戶

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `abbr` | text | 是 | 簡寫，不可重複（不分大小寫） |
| `name` | text | 否 | 全名 |
| `tax_id` | text | 否 | 統編／客戶編號 |
| `contact` | text | 否 | 聯絡人 |
| `phone` | text | 否 | 電話 |
| `email` | text | 否 | Email |
| `is_active` | boolean | 是 | 是否啟用 |

#### `customer_destinations` 收貨地點

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `customer_id` | bigint | 是 | 客戶（連結 `customers`） |
| `name` | text | 是 | 地點名稱 |
| `transport_mode` | text | 否 | 運輸方式 |
| `address` | text | 否 | 地址 |
| `requirement_tags` | text[] | 是 | 要求標籤，例如不可混櫃、限時進貨 |
| `note` | text | 否 | 出貨要求備註 |
| `is_active` | boolean | 是 | 是否啟用 |

#### `carriers` 物流業者

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `name` | text | 是 | 業者名稱，不可重複（不分大小寫） |
| `kind` | text | 是 | 承攬、快遞、陸運 |
| `contact` | text | 否 | 聯絡人 |
| `phone` | text | 否 | 電話 |
| `is_active` | boolean | 是 | 是否啟用 |

#### `production_lines` 產線

板、箱、件的產能分開設定。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `code` | text | 是 | 產線代號，不可重複（不分大小寫） |
| `name` | text | 否 | 名稱 |
| `capacity_pallet` | integer | 是 | 日產出（板） |
| `capacity_box` | integer | 是 | 日產出（箱） |
| `capacity_piece` | integer | 是 | 日產出（件） |
| `is_active` | boolean | 是 | 是否啟用 |

#### `parts` 料號

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `part_no` | text | 是 | 料號，不可重複（不分大小寫） |
| `name` | text | 否 | 品名 |
| `is_active` | boolean | 是 | 是否啟用 |

#### `production_line_parts` 產線可生產料號

同一產線的同一料號不可重複。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `line_id` | bigint | 是 | 產線（連結 `production_lines`） |
| `part_id` | bigint | 是 | 料號（連結 `parts`） |

#### `production_line_capacities` 產線每日產能

只記錄和預設產能不同的日期。同一產線、日期、單位不可重複。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `line_id` | bigint | 是 | 產線（連結 `production_lines`） |
| `work_date` | date | 是 | 日期 |
| `unit` | text | 是 | 板、箱、件 |
| `capacity` | integer | 是 | 當日產能，0 表示停工 |

#### `zones` 儲區

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `name` | text | 是 | 儲區名稱，不可重複 |
| `kind` | text | 是 | store 儲區、temp 臨時儲區、work 作業區、stage 待出貨儲位 |
| `function` | text | 否 | oqc 檢驗、pack 包裝、seal 封膜、box 分箱稱重 |
| `uses` | text[] | 是 | 待出貨儲位的用途，例如海運整櫃、空運、共用 |
| `dimension` | text | 否 | 尺寸 |
| `capacity_pallet` | integer | 否 | 容量（板），作業區不限 |
| `sort_order` | integer | 是 | 顯示順序 |
| `is_active` | boolean | 是 | 是否啟用 |

### 設定

#### `system_settings` 系統設定

全公司共用，每個設定一筆，項目見下方「系統設定項目」。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `key` | text | 是 | 設定代碼，不可重複 |
| `value` | jsonb | 是 | 設定值 |
| `updated_by` | bigint | 否 | 最後修改人（連結 `users`） |

系統設定項目：

| 設定代碼 | 說明 | 預設 |
|---|---|---|
| `timezone` | 系統時區 | `Asia/Taipei` |
| `oqc_days` | OQC 檢驗天數 | 1 |
| `post_process_days` | 後段處理天數 | 1 |
| `dispatch_lead_days` | 叫櫃／派車前置天數 | 2 |
| `auto_complete_production` | 發貨單建立後自動完成產出 | 關 |
| `oqc_gate` | OQC 未合格時：`block` 阻擋、`warn` 只提醒 | `block` |
| `is_bonded` | 是否為保稅區 | 否 |
| `container_optimization` | 貨櫃最佳化：開關、每日可裝櫃數、場外與場內超期費率 | 關 |
| `gantt_visibility` | 甘特圖顯示項目 | 全部顯示 |
| `notifications` | 提醒通知：總開關、截關、場外 Freetime、OQC 逾期、產出完成 | 全部開啟 |
| `assistant` | 小倉助理：開關、讀取功能 | 開啟 |

### 發貨單

#### `shipping_orders` 發貨單

總數量由料號明細加總，數量單位由運輸方式與出貨方式決定，兩者都不另外儲存。作廢後單號不可重複使用。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `order_no` | text | 是 | 發貨單號，不可重複（含已作廢） |
| `customer_id` | bigint | 是 | 客戶（連結 `customers`） |
| `destination_id` | bigint | 否 | 收貨地點（連結 `customer_destinations`） |
| `ship_date` | date | 是 | 出貨日 |
| `transport_mode` | text | 是 | 海運、空運、陸運、快遞 |
| `pack_type` | text | 是 | 整櫃、併櫃、整板、散箱、整車、散貨 |
| `note` | text | 否 | 備註 |
| `status` | text | 是 | active 有效、void 已作廢 |
| `voided_at` | timestamptz | 否 | 作廢時間 |
| `voided_by` | bigint | 否 | 作廢人（連結 `users`） |
| `void_reason` | text | 否 | 作廢原因 |

#### `shipping_order_lines` 料號明細

同一張發貨單的料號不可重複。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `order_id` | bigint | 是 | 發貨單（連結 `shipping_orders`） |
| `part_id` | bigint | 是 | 料號（連結 `parts`） |
| `line_id` | bigint | 是 | 指定產線（連結 `production_lines`） |
| `quantity` | integer | 是 | 數量，至少 1 |
| `sort_order` | integer | 是 | 顯示順序 |

### 生產與倉儲

#### `production_records` 產出紀錄

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `order_line_id` | bigint | 是 | 發貨單的料號明細（連結 `shipping_order_lines`） |
| `line_id` | bigint | 是 | 實際生產的產線（連結 `production_lines`） |
| `work_date` | date | 是 | 產出日期 |
| `quantity` | integer | 是 | 產出數量，至少 1 |

#### `oqc_inspections` OQC 檢驗

有不合格數量時，必須填寫原因。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `order_id` | bigint | 是 | 發貨單（連結 `shipping_orders`） |
| `inspected_on` | date | 是 | 檢驗日 |
| `inspector` | text | 否 | 檢驗人 |
| `passed_quantity` | integer | 是 | 合格數量 |
| `failed_quantity` | integer | 是 | 不合格數量 |
| `failure_reason` | text | 否 | 不合格原因 |

#### `stock_items` 儲區庫存

每筆代表一批貨目前在哪個儲區，出貨後數量歸零並保留。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `zone_id` | bigint | 是 | 所在儲區（連結 `zones`） |
| `order_id` | bigint | 否 | 發貨單，尚未指定時空白（連結 `shipping_orders`） |
| `production_record_id` | bigint | 否 | 來源產出（連結 `production_records`） |
| `quantity` | integer | 是 | 目前數量，不可小於 0 |
| `entered_at` | timestamptz | 是 | 進入目前儲區的時間 |
| `staged_at` | timestamptz | 否 | 首次進入待出貨儲位的時間 |

#### `stock_movements` 庫存異動

只能新增。取消出貨時新增一筆反向紀錄，不刪除原紀錄。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `stock_item_id` | bigint | 是 | 庫存（連結 `stock_items`） |
| `kind` | text | 是 | receive 進倉、move 移區、ship 出貨、unship 取消出貨、remove 移除 |
| `from_zone_id` | bigint | 否 | 來源儲區（連結 `zones`） |
| `to_zone_id` | bigint | 否 | 目的儲區（連結 `zones`） |
| `quantity` | integer | 是 | 異動數量，至少 1 |
| `user_id` | bigint | 否 | 操作人（連結 `users`） |

### 關務與運輸

#### `customs_details` 關務資料

一張發貨單一筆，Invoice 也只有一張。欄位依運輸方式使用，用不到的留空。標示不可重複的號碼，已作廢的發貨單除外，英文大小寫視為相同。主提單、訂艙編號、進倉編號、報單號碼可以多張單共用。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `order_id` | bigint | 是 | 發貨單，不可重複（連結 `shipping_orders`） |
| `carrier_id` | bigint | 否 | 物流業者（連結 `carriers`） |
| `booking_no` | text | 否 | 訂艙編號 |
| `so_no` | text | 否 | SO 號碼；海運整櫃不可重複，海運併櫃可共用 |
| `so_obtained_on` | date | 否 | SO 取得日 |
| `cutoff_date` | date | 否 | 截關日 |
| `etd` | date | 否 | 開航日 |
| `vessel` | text | 否 | 船名 |
| `voyage` | text | 否 | 航次 |
| `region_code` | text | 否 | 地區掛號：A 基掛、B 高掛、C 北掛、D 中掛 |
| `cfs_no` | text | 否 | 進倉編號 |
| `flight_no` | text | 否 | 航班 |
| `flight_date` | date | 否 | 起飛日 |
| `flight_obtained_on` | date | 否 | 航班取得日 |
| `mawb` | text | 否 | 主提單 |
| `hawb` | text | 否 | 分提單；不可重複 |
| `awb` | text | 否 | 快遞提單；不可重複 |
| `delivery_note_no` | text | 否 | 出貨單號（陸運）；不可重複 |
| `declaration_no` | text | 否 | 報單號碼 |
| `released_on` | date | 否 | 放行日 |
| `planned_container_count` | integer | 是 | 預計貨櫃數 |
| `invoice_no` | text | 否 | 發票號碼；不可重複 |
| `invoice_date` | date | 否 | 發票日期 |
| `invoice_currency` | text | 否 | 幣別 |
| `invoice_amount` | numeric(14,2) | 否 | 金額 |
| `invoice_term` | text | 否 | 貿易條件 |
| `invoice_note` | text | 否 | Invoice 備註 |

#### `packing_items` Packing List 明細

箱數、總毛重、總材積由此表加總，不另外儲存。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `order_id` | bigint | 是 | 發貨單（連結 `shipping_orders`） |
| `part_id` | bigint | 否 | 料號（連結 `parts`） |
| `package_no` | text | 否 | 編號 |
| `quantity_pcs` | integer | 否 | 數量（pcs） |
| `net_weight_kg` | numeric(10,3) | 否 | 淨重 |
| `gross_weight_kg` | numeric(10,3) | 否 | 毛重 |
| `length_cm` | numeric(8,2) | 否 | 長 |
| `width_cm` | numeric(8,2) | 否 | 寬 |
| `height_cm` | numeric(8,2) | 否 | 高 |
| `sort_order` | integer | 是 | 顯示順序 |

#### `transports` 貨櫃與派車

一張發貨單可有多個貨櫃或車次，一個貨櫃只屬於一張發貨單。貨櫃的 SO 與發貨單相同，不另外儲存。貨櫃專用欄位只用於海運整櫃。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `order_id` | bigint | 是 | 發貨單（連結 `shipping_orders`） |
| `vehicle_no` | text | 否 | 櫃號／車號；櫃號不可重複，已作廢的發貨單除外 |
| `container_type` | text | 否 | 櫃型 |
| `called_on` | date | 否 | 叫櫃日／派車日 |
| `arrived_on` | date | 否 | 到場日／交付日 |
| `picked_up_on` | date | 否 | 領空櫃日 |
| `planned_load_on` | date | 否 | 預計裝櫃日 |
| `gated_in_on` | date | 否 | 交重櫃日 |
| `free_days_outside` | integer | 否 | 場外免費期（天） |
| `free_days_inside` | integer | 否 | 場內免費期（天） |
| `is_schedule_locked` | boolean | 是 | 鎖定日期，不套用最佳化建議 |
| `is_completed` | boolean | 是 | 是否完成 |
| `completed_on` | date | 否 | 完成日 |
| `actual_quantity` | integer | 否 | 實際數量 |
| `note` | text | 否 | 備註 |

### 附件

#### `attachments` 附件

只存檔案資訊，檔案本身放在附件儲存空間。貨櫃照片和 OQC 報告也放在這裡。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `order_id` | bigint | 是 | 發貨單（連結 `shipping_orders`） |
| `transport_id` | bigint | 否 | 貨櫃照片所屬的貨櫃（連結 `transports`） |
| `oqc_inspection_id` | bigint | 否 | 所屬的 OQC 檢驗（連結 `oqc_inspections`） |
| `category` | text | 是 | Invoice、裝箱單、報關單、提單、進倉單、簽收單、驗貨報告、Email、照片、其他 |
| `file_name` | text | 是 | 原始檔名 |
| `content_type` | text | 是 | 檔案類型 |
| `size_bytes` | bigint | 是 | 檔案大小 |
| `storage_key` | text | 是 | 儲存位置，不可重複 |
| `uploaded_by` | bigint | 否 | 上傳人（連結 `users`） |

### 通知與匯入

#### `notifications` 通知紀錄

`dedupe_key` 由提醒項目、對象、到期日與收件人組成，避免重複通知。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `user_id` | bigint | 是 | 收件人（連結 `users`） |
| `kind` | text | 是 | cutoff 截關、freetime 場外到期、oqc_overdue OQC 逾期、production_done 產出完成 |
| `order_id` | bigint | 否 | 相關發貨單（連結 `shipping_orders`） |
| `transport_id` | bigint | 否 | 相關貨櫃（連結 `transports`） |
| `due_date` | date | 否 | 到期日 |
| `dedupe_key` | text | 是 | 重複判斷值，不可重複 |
| `status` | text | 是 | pending 待送、sent 已送出、failed 失敗 |
| `sent_at` | timestamptz | 否 | 送出時間 |
| `read_at` | timestamptz | 否 | 已讀時間 |

#### `push_devices` 推播裝置

第四階段先用於電腦瀏覽器，第八階段再加入手機。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `user_id` | bigint | 是 | 使用者（連結 `users`） |
| `platform` | text | 是 | desktop 電腦瀏覽器、mobile 手機 |
| `endpoint` | text | 是 | 推播位址，不可重複 |
| `p256dh_key` | text | 是 | 推播加密公鑰 |
| `auth_key` | text | 是 | 推播驗證碼 |
| `label` | text | 否 | 裝置名稱 |
| `revoked_at` | timestamptz | 否 | 停用時間 |

#### `scheduler_runs` 定時檢查紀錄

程式啟動時依此表判斷當天的時段是否已執行，未執行則補做。同一時段不可重複。

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `scheduled_for` | timestamptz | 是 | 應執行的時間，不可重複 |
| `started_at` | timestamptz | 是 | 開始時間 |
| `finished_at` | timestamptz | 否 | 完成時間 |
| `status` | text | 是 | running 執行中、success 完成、failed 失敗 |
| `error` | text | 否 | 錯誤訊息 |

#### `import_logs` 匯入紀錄

| 欄位 | 型別 | 必填 | 說明 |
|---|---|---|---|
| `user_id` | bigint | 否 | 匯入人（連結 `users`） |
| `kind` | text | 是 | 匯入類別 |
| `file_name` | text | 是 | 檔名 |
| `message` | text | 是 | 匯入結果 |
| `warning_count` | integer | 是 | 警告數 |

## 寫入時的檢查

以下規則由服務層在同一次交易中檢查，避免多人同時操作時數量不一致。

- 各儲區庫存加上已出貨的數量，不可超過該筆產出的數量。
- 移出 OQC 區的數量不可超過合格數量；設定為「只提醒」時，確認後仍可移動。
- 臨時儲區只能由產線產出進入，且不可超過容量。
- 海運整櫃已有貨櫃時不可清除 SO；已有貨櫃裝櫃完成時，SO 不可更改。
- 已有貨櫃或派車紀錄時，不可改成不同類型的運輸方式，須先刪除紀錄。
- SO（海運整櫃）、櫃號、發票號碼、分提單、快遞提單、陸運出貨單號已用於其他發貨單時，不可儲存。發貨單作廢後釋出號碼；取消作廢時，若號碼已被使用則不可取消。

## 待討論

- 權限表：各角色能查看和修改哪些資料。
- 附件儲存空間的位置與保留期限。
- 操作紀錄和通知紀錄的保留期限。
