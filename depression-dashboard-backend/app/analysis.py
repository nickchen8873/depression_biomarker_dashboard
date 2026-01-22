# app/analysis.py
import pandas as pd
from datetime import timedelta

def analyze_sleep_data(df: pd.DataFrame):
    """
    接收一個包含 'timestamp' 和 'stage' 的 DataFrame。
    回傳計算後的生物標記 (Dictionary)。
    """
    
    # 1. 預處理：確保時間格式正確並排序
    try:
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp').reset_index(drop=True)
    except Exception as e:
        return {"error": f"Data format error: {str(e)}"}

    # 2. 尋找入睡時間 (Sleep Onset)
    # 定義：第一筆 stage 不是 'wake' 的時間
    sleep_onset_row = df[df['stage'] != 'wake'].head(1)
    
    if sleep_onset_row.empty:
        return {"error": "No sleep detected (all wake)"}
        
    sleep_onset_time = sleep_onset_row.iloc[0]['timestamp']

    # 3. 計算 REM Latency (REM 潛伏期)
    # 邏輯：找入睡後的第一個 REM
    rem_rows = df[(df['stage'] == 'rem') & (df['timestamp'] > sleep_onset_time)]
    
    rem_latency_min = None
    risk_level = "Unknown"
    
    if not rem_rows.empty:
        first_rem_time = rem_rows.iloc[0]['timestamp']
        # 計算時間差 (分鐘)
        delta = first_rem_time - sleep_onset_time
        rem_latency_min = round(delta.total_seconds() / 60, 1)

        # === 核心風險判定邏輯 ===
        if rem_latency_min < 60:
            risk_level = "High Risk"  # 紅燈
        elif rem_latency_min < 90:
            risk_level = "Moderate"   # 黃燈
        else:
            risk_level = "Normal"     # 綠燈
    else:
        # 如果整晚都沒有 REM，這也是一種異常，但在這裡先標示 N/A
        rem_latency_min = -1 
        risk_level = "No REM Detected"

    # 4. 計算 Deep Sleep % (深層睡眠佔比)
    # 簡單算法：Deep 筆數 / 總筆數 (假設採樣頻率一致)
    # 進階算法應為：Deep 時間總和 / 總睡眠時間 (TST)
    total_epochs = len(df)
    deep_epochs = len(df[df['stage'] == 'deep'])
    
    deep_sleep_pct = 0
    if total_epochs > 0:
        deep_sleep_pct = round((deep_epochs / total_epochs) * 100, 1)

    # 5. 回傳給前端的資料結構
    return {
        "summary": {
            "sleep_onset": sleep_onset_time.strftime("%H:%M"),
            "rem_latency": rem_latency_min,
            "deep_sleep_pct": deep_sleep_pct,
            "risk_level": risk_level
        },
        "chart_data": {
            # 將時間轉為字串，方便 JSON 序列化
            "x": df['timestamp'].dt.strftime('%Y-%m-%d %H:%M:%S').tolist(),
            "y": df['stage'].tolist()
        }
    }