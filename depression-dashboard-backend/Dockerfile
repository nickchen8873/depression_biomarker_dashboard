# 使用輕量級 Python 映像檔
FROM python:3.11-slim

WORKDIR /app

# 先複製 requirements 安裝依賴 (利用 Docker Cache 加速)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 複製程式碼 (這行在開發模式下會被 Volume 覆蓋，但保留它是好習慣)
COPY . .

# 預設指令
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]