FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir faster-whisper==1.2.1
COPY models.py weights.json ./
COPY weights/ weights/
RUN python models.py
COPY *.py index.html capture.js ./
COPY policies/ policies/
COPY db/ db/
COPY evals/ evals/
USER 65534
CMD ["uvicorn","main:app","--host","0.0.0.0","--no-access-log"]
