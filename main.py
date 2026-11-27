import os
import requests
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="AMD Token Lab 繁中 ↔ 英文翻譯網頁")

# 從雲端環境變數讀取金鑰，不寫死在程式碼中
API_KEY = os.getenv("AMD_API_KEY")
API_URL = "https://amd.com"

class TranslateRequest(BaseModel):
    text: str
    model: str = "Gemma-4-31B-IT"

@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <!DOCTYPE html>
    <html lang="zh-Hant">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>繁體中文 ↔ 英文 雙向翻譯</title>
        <style>
            body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; max-width: 720px; margin: 40px auto; padding: 0 20px; background: #f8f9fa; color: #333; }
            h2 { text-align: center; color: #ed1c24; }
            .box { display: flex; flex-direction: column; gap: 15px; background: #fff; padding: 24px; border-radius: 12px; box-shadow: 0 2px 10px rgba(0,0,0,0.08); }
            .row { display: flex; gap: 10px; align-items: center; }
            select { padding: 8px 12px; font-size: 14px; border-radius: 6px; border: 1px solid #ccc; }
            textarea { width: 100%; height: 140px; padding: 12px; font-size: 16px; border: 1px solid #ccc; border-radius: 8px; resize: vertical; box-sizing: border-box; }
            button { background: #ed1c24; color: white; border: none; padding: 12px; font-size: 16px; border-radius: 8px; cursor: pointer; font-weight: bold; }
            button:hover { background: #c8141b; }
            button:disabled { background: #9aa0a6; cursor: not-allowed; }
            .copy-btn { background: #4a5568; padding: 6px 12px; font-size: 14px; align-self: flex-end; }
            .copy-btn:hover { background: #2d3748; }
            .result-box { background: #f1f3f4; min-height: 110px; padding: 14px; border-radius: 8px; white-space: pre-wrap; font-size: 16px; line-height: 1.6; }
        </style>
    </head>
    <body>
        <h2>繁體中文 ↔ 英文 雙向翻譯</h2>
        <div class="box">
            <div class="row">
                <label for="modelSelect"><strong>選擇模型：</strong></label>
                <select id="modelSelect">
                    <option value="Gemma-4-31B-IT" selected>Gemma-4-31B-IT（推薦，中英流暢）</option>
                    <option value="Qwen3.8-27B">Qwen3.8-27B（中文理解強）</option>
                    <option value="DeepSeek-V4.1-Flash">DeepSeek-V4.1-Flash（速度快）</option>
                </select>
            </div>
            <textarea id="inputText" placeholder="請輸入要翻譯的繁體中文或英文..."></textarea>
            <button id="btn" onclick="doTranslate()">立即翻譯</button>
            <div class="result-box" id="outputText">翻譯結果會顯示在這裡...</div>
            <button class="copy-btn" onclick="copyResult()">複製翻譯結果</button>
        </div>

        <script>
            async function doTranslate() {
                const text = document.getElementById("inputText").value.trim();
                const model = document.getElementById("modelSelect").value;
                const btn = document.getElementById("btn");
                const output = document.getElementById("outputText");

                if (!text) return;

                btn.disabled = true;
                btn.innerText = "翻譯中...";
                output.innerText = "正在透過 AMD Token Lab 翻譯，請稍候...";

                try {
                    const res = await fetch("/translate", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({ text: text, model: model })
                    });
                    const data = await res.json();
                    if (res.ok) {
                        output.innerText = data.translated;
                    } else {
                        output.innerText = "錯誤：" + (data.detail || "翻譯失敗");
                    }
                } catch (err) {
                    output.innerText = "連線發生錯誤：" + err.message;
                } finally {
                    btn.disabled = false;
                    btn.innerText = "立即翻譯";
                }
            }

            function copyResult() {
                const text = document.getElementById("outputText").innerText;
                navigator.clipboard.writeText(text);
                alert("已複製到剪貼簿！");
            }
        </script>
    </body>
    </html>
    """

@app.post("/translate")
def translate_text(req: TranslateRequest):
    if not API_KEY:
        raise HTTPException(status_code=500, detail="系統尚未設定 AMD_API_KEY 環境變數")

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": req.model,
        "messages": [
            {
                "role": "system",
                "content": "你是一個專業的台灣繁體中文與英文翻譯引擎。請自動判斷輸入文字的語言：若是英文，請翻譯成自然道地的台灣繁體中文；若是中文，請翻譯成自然流暢的英文。只輸出翻譯結果，絕對不要加任何解釋或引號。"
            },
            {
                "role": "user",
                "content": req.text
            }
        ],
        "temperature": 0.3
    }

    response = requests.post(API_URL, headers=headers, json=payload)

    if response.status_code != 200:
        raise HTTPException(status_code=response.status_code, detail=response.text)

    result = response.json()
    translated = result["choices"][0]["message"]["content"].strip()

    return {"translated": translated}
