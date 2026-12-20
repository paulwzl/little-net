# Little net

一般企業的ERP、MES跟WMS系統都相當成熟，但實務上企業的編制，生管、製造、關務跟倉儲大多有很緊密的關聯，業務建立出貨單後，若為出口，關務需依運輸方式的不同(海運、空運、快遞、國內陸運)及出貨方式的不同(打板、箱出等)，和承攬業者、快遞業者、及其他運輸業者做聯繫，過程有許多繁複的零碎資料需要紀錄以及實務上的安排，如海運的取得SO、調度貨櫃、空運的訂艙、快遞業者的取件聯繫，若資料量過大、因處理時效性的問題，往往都需要靠腦力來記憶。紀錄的動作雖然有試算表，但是相對不友善。

倉儲單位則需要做現場作業，如打包、捆線、封膜、歸儲位、裝櫃以及備貨。一個是文件上的處理、一個是實務上的操作，看似兩個完全性質不同的業務，卻有很多交集，譬如關務安排貨櫃可能需要跟倉儲單位做協調；倉儲可能需要知道製造排程預先整理儲位調整先進先出（依入庫日期）的順序。

這個專案不取代現有的ERP、MES跟WMS系統，而是補足各單位之間協作的空白，旨在將生管排程與產線產出、關務、倉管的資訊以透明化為目標開發一個通用範本，並結合AI人工智慧，做隨時的小助理。

第一階段將各單位需要的資訊工具建立起來，成立一個通用範本。

因為各企業的產品性質不同、有一般貨品、危險貨品、敏感貨品對應的處理方式不同，這一個階段的通用範本先以一般貨品為開發目的，故不納入批號管理及非一般貨品的開發。

因為AI工具的使用上具有查詢功能及修改功能，這個階段先以開放查詢功能為主，修改功能因AI的輸出具有機率性、可能判斷錯誤，且各家模型能力不一，故修改功能留至通用範本系統完成後再導入；導入後仍由AI建立草稿，經人員確認後才儲存。

這個系統的特色是以綜觀的角度、結合行事曆、甘特圖、流程圖來進行開發，為讓使用者友善程度最大化，並藉由圖形功能來進一步處理各職位所需要的細節。

## 技術架構

考量未來需與 MES／WMS／ERP 等系統串接，後端採用 Python 與 FastAPI，資料庫採用 PostgreSQL，並預留串接層，日後串接時不需更動核心邏輯。前端採用 TypeScript 與 React，以 Vite 建置，支援手機操作。

## 開發步驟

1. 模組開發：帳號權限骨架 → 主檔（客戶、收貨地點、物流業者、產線、料號、儲區）→ 發貨單 → 排程 → 產出 → 儲區 → 關務與運輸 → 行事曆、甘特圖、流程圖 → 報表、查詢匯出、Excel 匯入、Email 附件
2. AI 助理：以 Ollama 在自有主機執行 Qwen 開源模型，資料不送往外部服務，對中文使用者較友善。AI 僅供查詢，不能修改資料。從 Email 擷取資料列為日後規劃。
3. 測試：開發期間撰寫自動測試；部署至測試環境後，進行使用者驗收（UAT）。
4. 權限套用：依確認後的權限表套用規則，並依角色逐一測試。
5. 正式上線：部署至正式環境。

---

## 系統架構
```mermaid
flowchart TB
  U0["使用者<br/>倉管・關務・主管・系統管理員"]
  M0["手機 APP<br/>現場作業・拍照上傳・查詢"]

  subgraph FE["網頁前端｜TypeScript + React（Vite）"]
    direction LR
    F0["總覽<br/>行事曆・甘特圖・流程圖"]
    F1["作業頁面<br/>發貨單・產出・儲區・關務"]
    F2["主檔維護<br/>客戶・收貨地點・物流業者・產線・料號"]
    F3["報表・查詢匯出"]
    F4["小倉助理"]
  end

  subgraph BE["後端｜Python + FastAPI"]
    B0["API 層<br/>登入驗證・權限檢查"]
    subgraph SV["服務層"]
      direction LR
      S1["發貨單"]
      S2["排程引擎"]
      S3["產出・儲區"]
      S4["關務與運輸"]
      S5["匯入<br/>Excel・Email 附件"]
      S6["報表・匯出"]
    end
    B1["AI 查詢工具<br/>唯讀"]
    B2["串接層<br/>（預留）"]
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
  S5 --> D2
  B1 -->|唯讀查詢| D1
  B1 -->|呼叫模型| A1
  S6 --> O1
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
  class M0,F1,F2,F4,B0,S1,S3,S4,S5,S6,B1,D1,D2,A1 base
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
├── backend/              後端（FastAPI）
│   ├── app/
│   │   ├── api/          API 路由
│   │   ├── models/       資料表定義
│   │   ├── services/     商業邏輯（排程、儲區分配等）
│   │   ├── notifications/ 推播通知（截關提醒、產出完成等）
│   │   ├── integrations/ 串接層（預留給 MES／WMS／ERP）
│   │   ├── ai/           AI 助理（只提供查詢工具）
│   │   └── main.py
│   ├── tests/            後端自動測試
│   └── requirements.txt
├── frontend/             前端（React + Vite），網頁版與手機版（PWA）共用
│   ├── public/
│   │   ├── manifest.webmanifest  手機安裝設定（名稱、圖示、主題色）
│   │   └── icons/        手機主畫面圖示
│   ├── src/
│   │   ├── pages/        各頁面
│   │   ├── components/   共用元件（行事曆、甘特圖、流程圖、小倉粒子球等）
│   │   ├── api/          呼叫後端的函式
│   │   └── sw.ts         Service Worker（推播通知、安裝到主畫面）
│   └── package.json
├── prototype/            HTML 原型（需求參考用）
├── docs/                 文件（含手機版設計稿連結）
├── .env.example          環境變數範例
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
| `SECRET_KEY` | 登入憑證加密用的金鑰，每個環境都要不同 | 自行產生的隨機字串 |
| `OLLAMA_URL` | Ollama 位址 | `http://localhost:11434` |
| `OLLAMA_MODEL` | 使用的模型 | `qwen3:latest` |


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
uvicorn app.main:app --reload
```

啟動後 API 文件位於 http://localhost:8000/docs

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

### 預設帳號

| 帳號 | 密碼 | 角色 |
|---|---|---|
| admin | admin | 系統管理員 |


## 開發流程

- `main` 分支設為保護，不可直接推送。
- 每項工作從 `main` 開新分支，命名如 `feature/發貨單匯入`、`fix/甘特圖標記位置`。
- 完成後發 Pull Request，由另一位開發人員審查通過後再合併。
- 不得提交真實客戶資料、客戶名稱、`.env` 或任何密碼。

## 測試

```bash
# 後端
cd backend
pytest

# 前端
cd frontend
npm run test
```

合併到 `main` 前，所有測試都必須通過。