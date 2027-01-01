# Little net

**[▶ 線上體驗（Live Demo）](https://paulwzl.github.io/little-net/)**

> 內容皆為範例資料；您輸入的資料只存在自己的瀏覽器，不會上傳，換裝置或清除瀏覽資料後就會消失。<br>
> 請勿輸入真實客戶資料。

一般企業的ERP、MES跟WMS系統都相當成熟，但實務上企業的編制，生管、製造、關務跟倉儲大多有很緊密的關聯，業務建立出貨單後，若為出口，關務需依運輸方式的不同(海運、空運、快遞、國內陸運)及出貨方式的不同(打板、箱出等)，和承攬業者、快遞業者、及其他運輸業者做聯繫，過程有許多繁複的零碎資料需要紀錄以及實務上的安排，如海運的取得SO、調度貨櫃、空運的訂艙、快遞業者的取件聯繫，若資料量過大、因處理時效性的問題，往往都需要靠腦力來記憶。紀錄的動作雖然有試算表，但是相對不友善。

倉儲單位則需要做現場作業，如打包、捆線、封膜、歸儲位、裝櫃以及備貨。一個是文件上的處理、一個是實務上的操作，看似兩個完全性質不同的業務，卻有很多交集，譬如關務安排貨櫃可能需要跟倉儲單位做協調；倉儲可能需要知道製造排程預先整理儲位調整先進先出（依入庫日期）的順序。

這個專案不取代現有的ERP、MES跟WMS系統，而是補足各單位之間協作的空白，旨在將發貨單、關務、貨櫃安排的資訊以透明化為目標開發一個通用範本，並結合AI人工智慧，做隨時的小助理。

第一版將各單位需要的資訊工具建立起來，成立一個通用範本。

第一版不包含產線產出、OQC 檢驗、儲位分配與產線排程，備齊日由人員在發貨單填寫。流程圖保留這些步驟並以灰色顯示，日後有需要時再加入。

因為各企業的產品性質不同、有一般貨品、危險貨品、敏感貨品對應的處理方式不同，這一個階段的通用範本先以一般貨品為開發目的，故不納入批號管理及非一般貨品的開發。

因為AI工具的使用上具有查詢功能及修改功能，這個階段先以開放查詢功能為主，修改功能因AI的輸出具有機率性、可能判斷錯誤，且各家模型能力不一，故修改功能留至通用範本系統完成後再導入；導入後仍由AI建立草稿，經人員確認後才儲存。

這個系統的特色是以綜觀的角度、結合行事曆、甘特圖、流程圖來進行開發，為讓使用者友善程度最大化，並藉由圖形功能來進一步處理各職位所需要的細節。

## 系統特色

| 特色 | 說明 |
|---|---|
| 出貨全流程 | 從發貨單、關務到貨櫃安排與裝櫃完成，在同一個系統查看 |
| 圖形化總覽 | 結合行事曆、甘特圖、流程圖，快速掌握進度與卡關原因 |
| 貨櫃排程最佳化 | 以作業研究（OR）方法，依截關日、免費期與每日裝櫃量，建議領空櫃、裝櫃、交重櫃的日期；確認後才套用 |
| AI 助理「小倉」 | 以中文查詢系統資料，預設在自有主機執行模型，資料不送往外部服務；僅供查詢，不會修改資料 |

貨櫃排程最佳化在體驗版使用簡化的演算法，正式系統預計採用 OR-Tools。

## 技術架構

考量未來需與 MES／WMS／ERP 等系統串接，後端採用 Python 與 FastAPI，資料庫採用 PostgreSQL，並預留串接層，日後串接時不需更動核心邏輯。前端採用 TypeScript 與 React，以 Vite 建置，支援手機操作。

## 開發步驟

1. 模組開發：帳號權限骨架 → 主檔（客戶、收貨地點、料號、物流業者）→ 設定（叫櫃前置天數、保稅區等）→ 發貨單 → 建議日期 → 關務與運輸 → 貨櫃安排與最佳化 → 行事曆、甘特圖、流程圖 → 報表、查詢匯出、Excel 匯入、Email 附件 → 推播通知
2. AI 助理：預設以 Ollama 在自有主機執行 Qwen 開源模型，資料不送往外部服務，對中文使用者較友善。AI 僅供查詢，不能修改資料。從 Email 擷取資料列為日後規劃。開發時將呼叫模型的部分獨立，日後可依客戶需求改接 ChatGPT、Claude 等外部模型。
3. 測試：開發期間撰寫自動測試；完成後部署至測試環境。
4. 權限套用：依確認後的權限表套用規則，並依角色逐一測試。
5. 資安測試：由開發團隊在測試環境執行，修正弱點後複測，項目見「開發期程」。
6. 使用者驗收：在測試環境進行使用者驗收（UAT）。
7. 正式上線：部署至正式環境。
8. 手機版：電腦版上線後開發，另行資安測試與驗收，項目見「開發期程」。

---

## 系統架構
```mermaid
flowchart TB
  U0["使用者<br/>倉管・關務・主管・系統管理員"]
  M0["手機 APP<br/>現場作業・拍照上傳・查詢"]

  subgraph FE["網頁前端｜TypeScript + React（Vite）"]
    direction LR
    F0["總覽<br/>行事曆・甘特圖・流程圖"]
    F1["作業頁面<br/>發貨單・關務・貨櫃安排"]
    F2["主檔維護<br/>客戶・收貨地點・料號・物流業者"]
    F3["報表・查詢匯出"]
    F4["小倉助理"]
    F5["設定<br/>排程・關務・小倉"]
  end

  subgraph BE["後端｜Python + FastAPI"]
    B0["API 層<br/>登入驗證・權限檢查"]
    subgraph SV["服務層"]
      direction LR
      S1["發貨單"]
      S2["建議日期計算<br/>緩衝・取 SO・叫櫃"]
      S4["關務與運輸"]
      S5["匯入<br/>Excel・Email 附件"]
      S6["報表・匯出"]
      S8["貨櫃安排<br/>最佳化"]
      S9["帳號權限<br/>操作紀錄"]
      S10["設定"]
    end
    B1["AI 查詢工具<br/>唯讀"]
    B2["串接層<br/>（預留）"]
    B3["定時檢查<br/>截關提醒等"]
    B4["推播通知<br/>送至手機"]
  end

  subgraph DATA["資料"]
    direction LR
    D1[("PostgreSQL")]
    D2["附件儲存"]
  end

  subgraph AIH["自有主機"]
    A1["Ollama + Qwen"]
  end

  X1["MES・WMS・ERP<br/>（日後串接）"]
  O1["Excel・CSV 匯出檔"]
  N1["日後規劃：AI 從 Email 擷取資料<br/>建立草稿 → 人工確認後儲存"]

  U0 -->|電腦瀏覽器| FE
  U0 -->|手機| M0
  M0 -->|HTTPS| B0
  FE -->|HTTPS| B0
  B0 --> SV
  B0 --> B1
  SV --> D1
  SV --> D2
  B1 -->|唯讀查詢| SV
  B1 -->|呼叫模型| A1
  S6 --> O1
  B3 -->|查詢到期項目| SV
  B3 --> B4
  SV -.-> B2
  B2 -.-> X1
  N1 -.- S5

  classDef base  fill:#FFFFFF,stroke:#B4BAC1,stroke-width:1px,color:#15191E
  classDef soft  fill:#F4F5F6,stroke:#B4BAC1,stroke-width:1px,color:#15191E
  classDef pivot fill:#DFE2E5,stroke:#69707A,stroke-width:1.6px,color:#15191E
  classDef star  fill:#FFFFFF,stroke:#15191E,stroke-width:2.6px,color:#15191E
  classDef out   fill:#EAECEE,stroke:#3A4048,stroke-width:2px,color:#15191E
  classDef note  fill:#FAFAFB,stroke:#D6D9DD,stroke-width:1px,stroke-dasharray:4 3,color:#5A616B

  class U0 soft
  class M0,F1,F2,F4,F5,B0,S1,S4,S5,S6,S8,S9,S10,B1,B3,B4,D1,D2,A1 base
  class F0 star
  class S2 pivot
  class F3,O1 out
  class B2,X1,N1 note

  style FE   fill:#FCFCFD,stroke:#D6D9DD,stroke-width:1px,color:#5A616B
  style BE   fill:#FCFCFD,stroke:#D6D9DD,stroke-width:1px,color:#5A616B
  style SV   fill:#FCFCFD,stroke:#D6D9DD,stroke-width:1px,color:#5A616B
  style DATA fill:#FCFCFD,stroke:#D6D9DD,stroke-width:1px,color:#5A616B
  style AIH  fill:#FCFCFD,stroke:#D6D9DD,stroke-width:1px,color:#5A616B

  linkStyle default stroke:#8B9199,stroke-width:1.4px
```

## 開發期程

| 階段 | 內容 | 完成條件 |
|---|---|---|
| 第一階段：功能草稿及配色 | HTML 體驗版、環境色系，部署到 GitHub Pages 供使用者體驗並收集意見 | 功能範圍與配色定案 |
| 第二階段：基礎建置 | 資料庫、前後端骨架、帳號權限骨架、主檔、設定（含系統時區） | 能登入並維護主檔 |
| 第三階段：核心作業 | 發貨單、建議日期、關務與運輸、貨櫃安排 | 一張發貨單能從建立走到出貨 |
| 第四階段：總覽與通知 | 行事曆、甘特圖、流程圖、報表、查詢匯出、Excel 匯入、Email 附件、定時檢查與推播通知 | 體驗版的功能都已在正式系統完成（小倉除外），電腦瀏覽器能收到推播 |
| 第五階段：AI 助理 | 小倉查詢功能（唯讀） | 查詢結果與系統資料一致 |
| 第六階段：資安測試 | 建立測試環境、權限套用與逐角色測試、資安測試與修正 | 高風險以上的弱點全部修正並複測通過，其餘列入追蹤 |
| 第七階段：驗收與上線 | 使用者驗收（UAT）、正式環境部署 | 驗收通過並正式上線 |
| 第八階段：手機版 | 確認設計與功能範圍、開發、手機推播、手機資安測試與修正、使用者驗收（UAT）、上線 | 高風險以上的弱點全部修正並複測通過，手機能收到推播，驗收通過並正式上線 |

後續規劃（不在上述期程）：AI 修改功能、從 Email 擷取資料、MES／WMS／ERP 串接、外部 AI 模型串接。

外部 AI 模型（ChatGPT、Claude 等）串接原則：

- 預設使用自有主機的 Ollama。使用外部模型時，查詢結果會送往該服務，須經客戶書面同意後才啟用。
- 小倉的查詢工具與權限檢查不因模型而改變，仍只能查詢。
- 金鑰由客戶自行申請，只放在主機的 `.env`，不顯示在畫面上。
- 每種模型都以同一組問題測試，結果與系統資料一致才開放。

### 資安測試項目

由開發團隊執行，以 OWASP Top 10 為基礎。

| 項目 | 檢查重點 |
|---|---|
| 登入與帳號 | 臨時密碼強制修改、密碼加密儲存、登入失敗次數限制、登入逾時 |
| 權限 | 直接呼叫 API 也不能越權查看或修改 |
| 輸入與檔案 | 注入攻擊、惡意網頁語法，以及 Excel、Email、附件的上傳與預覽 |
| 小倉助理 | 不能被誘導修改資料或回答超出權限的內容，Ollama 不對外開放 |
| 套件與金鑰 | 第三方套件已知弱點，程式碼與 GitHub 中沒有密碼或金鑰 |
| 環境 | 全程 HTTPS、資料庫不對外開放、備份能還原、操作紀錄完整 |

手機版在第八階段另外檢查以下項目，並確認電腦版沒有受影響。

| 項目 | 檢查重點 |
|---|---|
| 手機遺失 | 能從系統登出該手機，並停止推播 |
| 手機內的資料 | 不留下密碼和不必要的客戶資料，登出後清除 |
| 推播內容 | 鎖定畫面不顯示客戶名稱等資訊 |
| 拍照上傳 | 只取用必要的權限，照片依角色權限查看 |

## 定時檢查與推播通知

定時檢查使用 APScheduler 3.x，以獨立程式執行，不放在 API 程式內，避免 API 開多個執行程序時重複發送。小倉不參與定時檢查，AI 未啟動時提醒仍照常運作。

- 檢查時間：每天 08:00 與 16:00（依系統時區，預設 `Asia/Taipei`）。
- 系統時區在設定頁選擇，全公司共用，只有系統管理員能修改；修改後，定時檢查改依新時區執行。時間一律以世界標準時間（UTC）儲存，顯示與匯出時才換算。
- 執行流程：時間到 → 透過服務層查詢到期項目 → 排除已通知過的項目 → 推播給負責的角色 → 寫入通知紀錄。
- 程式啟動時，先檢查當天應執行的時段是否已執行，未執行則補做。

| 提醒項目 | 觸發方式 |
|---|---|
| 截關前一天 | 定時檢查 |
| 場外 Freetime 到期 | 定時檢查 |

## 環境需求

> 以下為預計使用的版本。

| 項目 | 用途 | 建議版本 |
|---|---|---|
| Python | 後端 | 3.12 以上 |
| Node.js | 前端建置 | 22 LTS 以上 |
| PostgreSQL | 資料庫 | 16 以上 |
| Ollama | 執行 AI 模型（選用，不裝也能使用系統其他功能） | 最新版 |
| Git | 版本控制 | 最新版 |
| 手機瀏覽器 | 測試手機版（PWA） | Android：Chrome 最新版；iPhone：iOS 16.4 以上 |


## 目錄結構

```
.
├── .github/
│   ├── workflows/
│   │   ├── pages.yml     自動部署 draft 到 GitHub Pages
│   │   ├── security.yml  每次 PR 檢查套件弱點
│   │   └── test.yml      每次 PR 執行自動測試
│   └── dependabot.yml    每週檢查套件更新
├── backend/              後端（FastAPI）
│   ├── app/
│   │   ├── api/          API 路由
│   │   ├── models/       資料表定義
│   │   ├── schemas/      API 資料格式定義
│   │   ├── services/     商業邏輯（建議日期、貨櫃最佳化等）
│   │   ├── notifications/ 推播通知（截關提醒、場外 Freetime 到期等）
│   │   ├── integrations/ 串接層（預留給 MES／WMS／ERP）
│   │   ├── ai/           AI 助理（只提供查詢工具）
│   │   ├── scheduler.py  定時檢查（獨立執行，每天 08:00、16:00）
│   │   ├── manage_admin.py  建立系統管理員、重設密碼的指令
│   │   └── main.py
│   ├── alembic/          資料庫變更紀錄
│   ├── tests/            後端自動測試
│   ├── requirements.in   直接使用的執行用套件
│   ├── requirements.txt  由 requirements.in 產生，包含間接套件
│   ├── requirements-dev.in  直接使用的測試與格式檢查用套件
│   └── requirements-dev.txt  由 requirements-dev.in 產生，包含間接套件
├── frontend/             前端（React + Vite），網頁版與手機版（PWA）共用
│   ├── public/
│   │   ├── manifest.webmanifest  手機安裝設定（名稱、圖示、主題色）
│   │   └── icons/        手機主畫面圖示
│   ├── src/
│   │   ├── pages/        各頁面
│   │   ├── components/   共用元件（行事曆、甘特圖、流程圖、小倉粒子球等）
│   │   ├── api/          呼叫後端的函式
│   │   ├── testing/      自動測試共用的模擬後端
│   │   └── sw.ts         Service Worker（推播通知、安裝到主畫面）
│   └── package.json
├── draft/                HTML 雛型，部署到 GitHub Pages 供使用者體驗
│   ├── index.html        體驗版系統（單一檔案）
│   ├── design/           環境色系配置參數
│   └── phone/            手機版設計概念（待討論）
├── docs/                 文件（含手機版設計稿連結）
│   ├── api/              API 設計（共用規則、API 清單）
│   └── schema/           資料庫 schema 設計（關聯圖、欄位說明）
├── .env.example          環境變數範例
├── .gitignore            不上傳的檔案（.env、金鑰等）
└── README.md
```

## 環境變數

複製範例檔後，依自己的環境填入：

```bash
cp .env.example .env
```

| 變數 | 說明 | 範例 |
|---|---|---|
| `DATABASE_URL` | 資料庫連線字串 | `postgresql://user:password@localhost:5432/shipdash` |
| `SECRET_KEY` | 登入憑證加密用的金鑰，至少 32 個字，每個環境都要不同；未設定時後端無法啟動 | 自行產生的隨機字串，產生方式見 `.env.example` |
| `OLLAMA_URL` | Ollama 位址 | `http://localhost:11434` |
| `OLLAMA_MODEL` | 使用的模型 | `qwen3:latest` |
| `VAPID_PUBLIC_KEY` | 推播通知公鑰 | 自行產生 |
| `VAPID_PRIVATE_KEY` | 推播通知私鑰，不可上傳到 GitHub | 自行產生 |
| `VAPID_SUBJECT` | 推播聯絡信箱 | `mailto:admin@example.com` |


## 本機啟動

### 1. 取得程式碼

```bash
git clone <repo 網址>
cd <專案資料夾>
cp .env.example .env
```

### 2. 資料庫

建立一個空的 PostgreSQL 資料庫（名稱與 `.env` 的 `DATABASE_URL` 一致）。

### 3. 後端

```bash
cd backend
python -m venv .venv
# Windows：.venv\Scripts\activate
# macOS／Linux：source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head          # 建立資料表
python -m app.manage_admin create  # 建立第一個系統管理員，只需執行一次
uvicorn app.main:app --reload
```

啟動後 API 文件位於 http://localhost:8000/docs

新增或更新後端套件時，只修改 `requirements.in` 或 `requirements-dev.in`，再重新產生 `.txt`，不直接修改 `.txt`。`psycopg` 與 `psycopg-binary` 必須是相同版本：

```bash
pip install uv
uv pip compile --universal --python-version 3.12 --output-file requirements.txt requirements.in
uv pip compile --universal --python-version 3.12 --output-file requirements-dev.txt requirements-dev.in
```

定時檢查另開一個終端機執行（同樣在 `backend` 資料夾、啟用虛擬環境後）：

```bash
python -m app.scheduler
```

### 4. 前端

```bash
cd frontend
npm install
npm run dev
```

開啟 http://localhost:5173

### 5. AI 助理（選用）

```bash
ollama pull qwen3:latest
```

Ollama 安裝後會在 http://localhost:11434 執行。未啟動時，系統其他功能不受影響。

### 系統管理員帳號

系統沒有預設密碼。在 `backend` 資料夾、啟用虛擬環境後執行：

| 用途 | 指令 |
|---|---|
| 建立第一個系統管理員，已有啟用中的系統管理員時不會建立 | `python -m app.manage_admin create` |
| 忘記密碼時重設，同時解除鎖定並登出所有裝置 | `python -m app.manage_admin reset` |

帳號預設為 `admin`，使用其他名稱時加上 `--username 名稱`。

執行後輸入兩次新密碼，輸入時畫面不會顯示。密碼須為 15 到 128 個字，不可包含帳號，也不可使用常見的密碼。


## 開發流程

- `main` 分支設為保護，不可直接推送。
- 每項工作從 `main` 開新分支，命名如 `feature/發貨單匯入`、`fix/甘特圖標記位置`。
- 完成後發 Pull Request，由另一位開發人員審查通過後再合併。
- 不得提交真實客戶資料、客戶名稱、`.env` 或任何密碼。

### 分工方式

本專案由兩位開發人員與 Claude 共同開發，都遵守[程式碼標準](docs/coding-standards.md)。

1. 每一輪先列出需要的程式，由開發人員決定各自負責的項目。
2. 各自開分支、Commit、送 PR。
3. 由另一位開發人員審查，通過後合併。

| 工作 | 開發人員 | Claude |
|---|---|---|
| 一般程式 | 撰寫並送 PR | 撰寫並送 PR，只做已分配的項目 |
| 資安相關程式（登入、密碼、登入憑證、權限檢查、部署與 GitHub Actions） | 上傳並送 PR | 撰寫並提供檔案，不自行上傳 |
| 檢查失敗或衝突 | 確認後決定由誰修正 | 收到要求後才修正 |
| 審查、核准、合併 | 負責 | 不參與 |
| GitHub 設定、密碼、金鑰、真實客戶資料 | 負責 | 不接觸 |

Claude 的 PR 會顯示為連結帳號的開發人員送出，由另一位開發人員審查。Claude 的完整規則見 [CLAUDE.md](CLAUDE.md)。

### 自動安全檢查

| 檢查 | 時機 | 處理方式 |
|---|---|---|
| 套件弱點（Dependency review） | 每次 PR | 新增或變更的套件有高風險以上的已知弱點時不通過，修正後才能合併 |
| 套件弱點通知（Dependabot） | 持續檢查 | 現有套件發現弱點時通知，並自動建立修正 PR |
| 套件更新（Dependabot） | 每週 | 有新版本時自動建立 PR，審查後合併 |
| 金鑰外洩（Secret scanning、Push protection） | 每次推送 | 偵測到金鑰時擋下推送 |
| 自動測試（後端與前端，含下列安全測試） | 每次 PR，第二階段開始 | 測試不通過時不能合併 |
| 程式碼弱點（CodeQL） | 每次 PR，第二階段開始 | 發現弱點時在 PR 上標示，修正後再合併 |

自動測試必須包含以下安全測試：

| 測試 | 防止的問題 |
|---|---|
| 新增使用者後，資料庫裡不是原始密碼 | 密碼存成明文 |
| 所有 API 的回傳欄位都沒有密碼、推播金鑰（臨時密碼只在新增使用者和重設密碼時回傳一次） | 不小心回傳敏感資料 |
| 系統紀錄和操作紀錄中沒有密碼 | 從紀錄外洩 |
| 未登入時，除了登入以外的 API 都被拒絕 | 新 API 忘了檢查登入 |
| 權限不足時被拒絕 | 越權（權限表定案後加入） |
| 沒有 CSRF 權杖的修改請求被拒絕 | 其他網站冒用使用者的登入狀態 |

- 金鑰一旦外洩，須立即作廢並重新產生，只刪除檔案或紀錄不夠。
- 自動檢查主要辨識格式固定的金鑰，一般密碼不一定能偵測，提交前仍須自行確認。

### 部署

| 環境 | 部署方式 |
|---|---|
| 體驗版（GitHub Pages） | `draft/` 的變更合併到 `main` 後自動部署 |
| 測試環境 | 合併到 `main` 且自動測試通過後自動部署 |
| 正式環境 | 在測試環境確認後，經人工核准才部署 |

測試環境與正式環境的雲端主機尚未決定，決定後再建立自動部署。

## 測試

後端測試需要一個獨立的空資料庫，名稱必須以 `_test` 結尾，避免誤用開發或正式資料。預設使用 `postgresql://postgres:postgres@localhost:5432/shipdash_test`，帳號或密碼不同時，以環境變數 `TEST_DATABASE_URL` 指定。

```bash
# 後端
cd backend
pip install -r requirements-dev.txt
pytest

# 前端
cd frontend
npm run test
```

合併到 `main` 前，所有測試都必須通過。