# API 設計

本文件說明 API 的共用規則和清單。目前是設計稿，第二階段起依各階段建立。

各 API 的詳細欄位由 FastAPI 依程式自動產生，後端啟動後開啟 http://localhost:8000/docs 查看，不在本文件重複列出。資料表說明見 [資料庫 schema 設計](../schema/README.md)。

## 共用規則

### 網址與格式

- 網址開頭統一為 `/api/v1`，下方清單省略不寫。日後有不相容的修改時，改用 `/api/v2`。
- 傳送與回傳都使用 JSON，檔案上傳和下載除外。
- 時間使用 UTC，例如 `2026-12-27T05:23:00Z`。日期使用 `YYYY-MM-DD`，不換算時區。

### 登入

- 使用瀏覽器 Cookie，設定 `HttpOnly`、`Secure`、`SameSite=Lax`，前端程式讀不到登入憑證。
- 登入憑證記錄在 `user_sessions`，登出、停用帳號或重設密碼後，舊的登入立即失效。
- 會修改資料的請求，另外檢查 CSRF 權杖，避免被其他網站冒用。權杖由 `/auth/login` 和 `/auth/me` 的 `csrf_token` 取得，放在請求標頭 `X-CSRF-Token`。
- 閒置或超過最長天數後須重新登入，時間由設定 `login_session` 決定。可以同時登入多台裝置；修改密碼後，其他裝置的登入立即失效。
- 密碼連續錯誤 5 次，鎖定帳號 15 分鐘，修改密碼時輸入錯誤的目前密碼也計入。鎖定期間不能重新登入，已登入的裝置不受影響。
- 密碼須為 15 到 128 個字，不強制大小寫或符號，不可包含帳號，也不可使用常見的密碼，或由同一段文字重複組成的密碼。
- 新增使用者和重設密碼時，由系統產生臨時密碼，7 天內有效，登入後必須修改。過期後不能登入，回傳 401 和 `temporary_password_expired`，由系統管理員再次重設。
- 須修改密碼的使用者，修改前只能使用 `/auth/me`、`/auth/change-password` 和 `/auth/logout`，其他 API 回傳 403 和 `password_change_required`。
- 除了 `/auth/login` 和 `/health`，所有 API 都必須登入。`/health` 只回傳系統是否正常，供部署與監控使用。
- 手機若做成 APP，再另外增加適合 APP 的登入方式。

### 權限

- 每個 API 都在後端檢查權限，不能只靠前端隱藏按鈕。系統管理員擁有所有權限，不需逐項設定。
- 刪除客戶、料號、物流業者，以及修改料號與品名，只限系統管理員，不能在角色權限中開放給其他角色。
- 已被發貨單使用（含已作廢）的客戶、料號、物流業者，系統管理員也不能刪除，回傳 409。
- 後台的 API（`/users`、`/user-sessions`、`/roles`、`/audit-logs`）只限系統管理員。
- 系統管理員不能停用自己、不能重設自己的密碼（改用 `/auth/change-password`），也不能從裝置清單登出目前的裝置（改用 `/auth/logout`），回傳 409。因為不能停用自己，至少會保留一位系統管理員。
- 操作紀錄只能查詢，沒有修改或刪除的 API。可以用 `search`（操作人、內容或 IP 位址）、`entity_type`（`users` 帳號管理、`user_sessions` 登入與登出）、`date_from` 和 `date_to`（依系統時區，包含當天）篩選，由新到舊排列。
- 各角色能使用哪些 API，待權限表定案後補上。

### 回傳內容

- 回傳欄位在 `backend/app/schemas/` 逐一列出，不直接回傳整筆資料表。
- 密碼（含加密後）、推播金鑰、附件儲存位置，任何 API 都不可回傳。唯一的例外是臨時密碼，只在新增使用者和重設密碼時回傳一次。

### 清單

- 分頁使用 `page`（從 1 開始）和 `page_size`（預設 50，最多 200）。
- 回傳 `items`（資料）和 `total`（總筆數）。
- 篩選條件放在網址參數，例如 `/shipping-orders?ship_from=2026-12-01&customer_id=3`。

### 多人同時編輯

- 有 `version` 的資料，修改時須帶上讀取時的 `version`。
- 資料已被別人更新時回傳 409，由使用者重新載入後再修改，不會直接覆蓋。

### 錯誤回傳

| 狀態碼 | 意義 | 例子 |
|---|---|---|
| 401 | 未登入或登入逾時 | |
| 403 | 沒有權限 | |
| 404 | 找不到資料 | |
| 409 | 違反卡控，或資料已被更新 | 發票號碼重複、料號已停用 |
| 422 | 格式錯誤或缺少必填欄位 | 日期格式錯誤 |
| 429 | 嘗試次數過多 | 連續登入失敗 |

錯誤內容格式固定，`message` 可直接顯示給使用者：

```json
{
  "code": "invoice_no_duplicated",
  "message": "發票號碼 INV-2610-001 已用於 SH-2611001，不可重複使用",
  "field": "invoice_no"
}
```

設定為「只提醒」的規則，第一次回傳 409 和 `confirm_required`，使用者確認後，帶上 `confirm: true` 重新送出。

## API 清單

「資料表」為「即時計算」的，結果由服務層計算，不儲存。

### 第二階段

#### 系統狀態

| 方法 | 網址 | 用途 | 資料表 |
|---|---|---|---|
| GET | `/health` | 後端與資料庫是否正常，不需登入 | 無 |

#### 登入與帳號

| 方法 | 網址 | 用途 | 資料表 |
|---|---|---|---|
| POST | `/auth/login` | 登入 | `users`、`user_sessions` |
| POST | `/auth/logout` | 登出 | `user_sessions` |
| GET | `/auth/me` | 目前登入者與權限 | `users`、`role_permissions` |
| POST | `/auth/change-password` | 修改自己的密碼 | `users` |
| GET | `/auth/sessions` | 自己登入中的裝置 | `user_sessions` |
| DELETE | `/auth/sessions/{id}` | 登出指定裝置 | `user_sessions` |
| GET | `/user-sessions` | 所有使用者登入中的裝置 | `user_sessions`、`users` |
| DELETE | `/user-sessions/{id}` | 管理員登出指定裝置 | `user_sessions` |
| GET、POST | `/users` | 使用者清單、新增 | `users` |
| PATCH | `/users/{id}` | 修改姓名、停用或重新啟用 | `users` |
| POST | `/users/{id}/reset-password` | 重設密碼，下次登入須修改 | `users` |
| POST | `/users/{id}/unlock` | 解除登入鎖定 | `users` |
| GET | `/roles` | 角色清單與權限 | `roles`、`role_permissions` |
| PUT | `/roles/{id}/permissions` | 設定角色權限 | `role_permissions` |
| GET | `/audit-logs` | 操作紀錄 | `audit_logs`、`users` |

#### 主檔

| 方法 | 網址 | 用途 | 資料表 |
|---|---|---|---|
| GET、POST | `/customers` | 客戶清單、新增 | `customers` |
| GET、PATCH | `/customers/{id}` | 查看、修改、停用 | `customers`、`customer_destinations` |
| DELETE | `/customers/{id}` | 刪除沒有使用過的客戶與其收貨地點，只限系統管理員 | `customers`、`customer_destinations` |
| POST | `/customers/{id}/destinations` | 新增收貨地點 | `customer_destinations` |
| PATCH | `/destinations/{id}` | 修改、停用收貨地點 | `customer_destinations` |
| GET、POST | `/carriers` | 物流業者清單、新增 | `carriers` |
| GET、PATCH | `/carriers/{id}` | 查看、修改、停用 | `carriers` |
| DELETE | `/carriers/{id}` | 刪除沒有使用過的物流業者，只限系統管理員 | `carriers` |
| GET、POST | `/parts` | 料號清單、新增 | `parts` |
| GET、PATCH | `/parts/{id}` | 查看、停用、重新啟用；修改料號與品名只限系統管理員 | `parts` |
| DELETE | `/parts/{id}` | 刪除沒有使用過的料號，只限系統管理員 | `parts` |

#### 系統設定

| 方法 | 網址 | 用途 | 資料表 |
|---|---|---|---|
| GET | `/settings` | 所有設定 | `system_settings` |
| PATCH | `/settings/{key}` | 修改一項設定 | `system_settings` |

### 第三階段

#### 發貨單與建議日期

| 方法 | 網址 | 用途 | 資料表 |
|---|---|---|---|
| GET、POST | `/shipping-orders` | 發貨單清單、新增 | `shipping_orders`、`shipping_order_lines` |
| GET、PATCH | `/shipping-orders/{id}` | 查看、修改表頭 | `shipping_orders` |
| PUT | `/shipping-orders/{id}/lines` | 修改料號明細 | `shipping_order_lines` |
| POST | `/shipping-orders/{id}/void` | 作廢，須填原因 | `shipping_orders` |
| POST | `/shipping-orders/{id}/unvoid` | 取消作廢，須填原因 | `shipping_orders` |
| GET | `/shipping-orders/{id}/audit-logs` | 該單的修改紀錄 | `audit_logs` |
| GET | `/schedule` | 所有發貨單的緩衝天數、建議取 SO／航班與叫櫃／派車區間 | 即時計算 |
| GET | `/shipping-orders/{id}/schedule` | 單張發貨單的緩衝天數與建議區間 | 即時計算 |

#### 關務與運輸

| 方法 | 網址 | 用途 | 資料表 |
|---|---|---|---|
| GET、PUT、DELETE | `/shipping-orders/{id}/customs` | 查看、儲存、清除關務資料 | `customs_details` |
| GET、PUT | `/shipping-orders/{id}/packing-items` | 查看、儲存 Packing List | `packing_items` |
| GET | `/transports` | 貨櫃與派車清單（貨櫃安排頁） | `transports` |
| POST | `/shipping-orders/{id}/transports` | 新增貨櫃或派車 | `transports` |
| PATCH、DELETE | `/transports/{id}` | 修改、刪除 | `transports` |
| POST | `/transports/{id}/complete` | 裝櫃完成、交付完成 | `transports` |
| POST | `/transports/{id}/reopen` | 取消完成 | `transports` |
| POST | `/container-optimization` | 計算貨櫃最佳化建議，不儲存 | 即時計算 |
| POST | `/container-optimization/apply` | 套用確認後的建議 | `transports` |

#### 附件

| 方法 | 網址 | 用途 | 資料表 |
|---|---|---|---|
| GET、POST | `/shipping-orders/{id}/attachments` | 附件清單、上傳 | `attachments` |
| GET、DELETE | `/attachments/{id}` | 下載或預覽、刪除 | `attachments` |

### 第四階段

#### 總覽、報表與匯入

| 方法 | 網址 | 用途 | 資料表 |
|---|---|---|---|
| GET | `/calendar` | 行事曆 | 即時計算 |
| GET | `/gantt` | 甘特圖 | 即時計算 |
| GET | `/shipping-orders/{id}/flow` | 流程圖各節點狀態 | 即時計算 |
| GET | `/reports/shipments` | 出貨統計（週、月、年） | 即時計算 |
| GET | `/exports/shipping-orders` | 依查詢條件匯出 Excel、CSV | 即時計算 |
| GET | `/imports/templates/{kind}` | 下載匯入範本 | — |
| POST | `/imports/preview` | 檢查上傳的 Excel，不寫入 | — |
| POST | `/imports/confirm` | 全部正確時，整批寫入 | `import_logs` |
| GET | `/imports` | 匯入紀錄 | `import_logs` |

#### 通知

| 方法 | 網址 | 用途 | 資料表 |
|---|---|---|---|
| GET | `/notifications` | 自己的通知 | `notifications` |
| POST | `/notifications/{id}/read` | 標示已讀 | `notifications` |
| GET、POST | `/push-devices` | 自己的推播裝置、新增 | `push_devices` |
| DELETE | `/push-devices/{id}` | 停用裝置 | `push_devices` |
| GET | `/scheduler-runs` | 定時檢查執行紀錄 | `scheduler_runs` |

### 第五階段

#### 小倉助理

| 方法 | 網址 | 用途 | 資料表 |
|---|---|---|---|
| GET | `/assistant/status` | 小倉是否可用 | — |
| POST | `/assistant/chat` | 提問，逐字回傳答案，只能查詢 | 即時計算 |
