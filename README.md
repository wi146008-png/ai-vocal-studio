# AI Vocal Studio — 多 Agent 全自動詞曲創作、個人歌聲翻唱與網站發布系統

本專案結合 **Gemini API (`google-genai`)**、**`gcui-art/suno-api`**、**Demucs**、**Seed-VC（10 秒乾聲零樣本轉換）** 與 **GitHub Pages 規範化作品網站**，並透過 [`AGENTS.md`](./AGENTS.md) 與 [`CLAUDE.md`](./CLAUDE.md) 建立可重複擴充的開發規則。

## 快速預覽作品網站

```bash
python3 -m http.server 8000 --directory docs
# 開啟瀏覽器訪問 http://localhost:8000
```

## 快速依照規則新增頁面（給人類與 AI Agent）

```bash
python3 scripts/new_page.py --slug "albums" --title "精選專輯" --nav-label "專輯" --description "依主題收錄的 AI 原創專輯"
python3 scripts/validate_site.py
```

## 啟動全自動音樂創作 Pipeline

1. 複製環境設定並填入 `GEMINI_API_KEY` 與 `SUNO_COOKIE`：
   ```bash
   cp .env.example .env
   ```
2. 啟動本地 `gcui-art/suno-api` Docker 容器：
   ```bash
   docker compose up -d
   ```
3. 安裝 Python 依賴並準備 `Seed-VC` + 10 秒個人清唱乾聲（放到 `voice_assets/my_voice_10s.wav`）：
   ```bash
   pip3 install -r requirements.txt
   git clone https://github.com/Plachtaa/seed-vc.git external/seed-vc
   ```
4. 執行全自動創作與發布（可先加 `--dry-run` 測試 Gemini 企劃與歌詞）：
   ```bash
   python3 -m pipeline.orchestrator --topic "深夜台北的霓虹雨" --dry-run
   python3 -m pipeline.orchestrator --topic "深夜台北的霓虹雨" --push
   ```
