FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend backend
COPY knowledge_base knowledge_base
COPY database database
COPY supabase/migrations supabase/migrations
COPY datasets datasets
COPY tests tests
COPY scripts scripts
USER 10001
CMD ["python","-m","uvicorn","backend.main:app","--host","0.0.0.0","--port","8000"]
