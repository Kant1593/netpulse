# ---------- Stage 1: Builder ----------
FROM python:3.12-slim AS builder

WORKDIR /build

# ติดตั้ง build tools เฉพาะใน stage นี้ (จะไม่ถูกคัดลอกไป image สุดท้าย)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# สร้าง venv แยกไว้ที่ /opt/venv เพื่อยกไปใช้ใน runtime stage
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# ---------- Stage 2: Runtime ----------
FROM python:3.12-slim AS runtime

# ป้องกัน Python สร้างไฟล์ .pyc และให้ print/log ออก stdout ทันที (สำคัญมากสำหรับ docker logs)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    NETPULSE_DB_PATH="/data/netpulse.db"

WORKDIR /app

# สร้าง non-root user และโฟลเดอร์เก็บ SQLite database
RUN addgroup --system appgroup \
    && adduser --system --ingroup appgroup appuser \
    && mkdir -p /data \
    && chown -R appuser:appgroup /app /data

# คัดลอกเฉพาะ venv ที่ติดตั้งแพ็กเกจเสร็จแล้วและโค้ดแอป
COPY --from=builder /opt/venv /opt/venv
COPY --chown=appuser:appgroup app/ ./app/

# TODO 1: สลับผู้ใช้งานเป็น appuser (non-root)
USER appuser

# TODO 2: ประกาศ EXPOSE พอร์ต 8000
EXPOSE 8000

# TODO 3: เขียน CMD รัน uvicorn ให้ bind ทุก interface (0.0.0.0) พอร์ต 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
