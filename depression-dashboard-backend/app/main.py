# app/main.py
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import io
from .analysis import analyze_sleep_data # 引入剛剛寫好的邏輯

app = FastAPI()

# CORS 設定 (保持不變)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"status": "Backend is running"}

@app.post("/analyze/upload")
async def analyze_file(file: UploadFile = File(...)):
    """
    上傳 CSV 檔案並進行睡眠結構分析
    """
    # 1. 檢查檔案格式
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")
    
    try:
        # 2. 讀取檔案內容
        contents = await file.read()
        # 將 bytes 解碼並轉為 Pandas DataFrame
        df = pd.read_csv(io.StringIO(contents.decode('utf-8')))
        
        # 3. 檢查必要欄位
        required_cols = {'timestamp', 'stage'}
        if not required_cols.issubset(df.columns):
             missing = required_cols - set(df.columns)
             raise HTTPException(status_code=400, detail=f"Missing columns: {missing}")

        # 4. 呼叫核心邏輯
        result = analyze_sleep_data(df)
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
            
        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))