from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import io
import json
from datetime import datetime, timedelta
from .analysis import analyze_sleep_data

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def process_fitbit_json(json_data):
    """
    將 Fitbit JSON 轉換為標準的 Pandas DataFrame (timestamp, stage)。
    """
    # 1. 檢查資料結構
    if "days" not in json_data or not json_data["days"]:
        raise ValueError("JSON format incorrect: missing 'days' list")

    # 為了 MVP，我們目前只取第一天 (days[0]) 的數據進行分析
    # 如果未來要做多天切換，可以在這裡擴充
    day_log = json_data["days"][0]
    base_date_str = day_log.get("date") # 例如 "2025-12-16"
    segments = day_log.get("segments", [])

    if not segments:
        raise ValueError("No sleep segments found in data")

    # 2. 建立標準化列表
    normalized_data = []
    
    # 用來處理跨日問題 (例如 23:00 入睡，但日期是隔天)
    # 邏輯：Fitbit 的 date 通常是「醒來的那一天」。
    # 如果我們看到時間是 20:00~23:59，通常代表是「前一天」。
    base_date = datetime.strptime(base_date_str, "%Y-%m-%d")

    for seg in segments:
        time_str = seg["start"] # "23:00" or "01:59"
        stage = seg["stage"]
        
        # 簡單的時間解析
        hour = int(time_str.split(":")[0])
        
        # 判斷是否為前一晚的數據 (假設晚上 6 點後算前一天，早上算當天)
        # 這是一個啟發式算法 (Heuristic)，適用於絕大多數睡眠情境
        current_date = base_date
        if hour > 18: 
            current_date = base_date - timedelta(days=1)
            
        timestamp_str = f"{current_date.strftime('%Y-%m-%d')} {time_str}:00"
        
        normalized_data.append({
            "timestamp": timestamp_str,
            "stage": stage
        })

    # 3. 重要：Fitbit 有提供最後一段的 "end" 時間
    # 我們的 analysis.py 是靠 "下一筆 - 這一筆" 來算時間
    # 所以必須補上最後一個結束點，標記為 wake (或 dummy)，確保最後一段 REM/Deep 被算到
    last_seg = segments[-1]
    last_time_str = last_seg["end"]
    last_hour = int(last_time_str.split(":")[0])
    
    last_date = base_date
    if last_hour > 18:
         last_date = base_date - timedelta(days=1)

    normalized_data.append({
        "timestamp": f"{last_date.strftime('%Y-%m-%d')} {last_time_str}:00",
        "stage": "wake" # 結束點通常是醒來
    })

    return pd.DataFrame(normalized_data)

@app.get("/")
def read_root():
    return {"status": "Backend is running"}

@app.post("/analyze/upload")
async def analyze_file(file: UploadFile = File(...)):
    try:
        content_type = file.content_type
        filename = file.filename
        contents = await file.read()
        
        df = None

        # A. 處理 JSON (Fitbit 格式)
        if content_type == "application/json" or filename.endswith(".json"):
            json_data = json.loads(contents.decode('utf-8'))
            try:
                df = process_fitbit_json(json_data)
            except ValueError as ve:
                raise HTTPException(status_code=400, detail=str(ve))

        # B. 處理 CSV (原本的格式)
        elif content_type == "text/csv" or filename.endswith(".csv"):
            df = pd.read_csv(io.StringIO(contents.decode('utf-8')))
        
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format. Please upload CSV or JSON.")

        # C. 執行通用分析 (analysis.py)
        # 這裡不需要改任何邏輯，因為 df 已經被統整了
        required_cols = {'timestamp', 'stage'}
        if not required_cols.issubset(df.columns):
             missing = required_cols - set(df.columns)
             raise HTTPException(status_code=400, detail=f"Missing columns: {missing}")

        result = analyze_sleep_data(df)
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
            
        return result

    except Exception as e:
        import traceback
        traceback.print_exc() # 在後端印出詳細錯誤方便除錯
        raise HTTPException(status_code=500, detail=str(e))