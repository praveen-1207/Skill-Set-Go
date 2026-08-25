FROM python:3.12-slim

WORKDIR /app

# System deps for pypdf/python-docx (no extra system libs actually needed,
# but keep pip tooling current).
RUN pip install --no-cache-dir --upgrade pip

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

EXPOSE 8000

# Uses the PORT env var if set (common on managed platforms), else 8000.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
