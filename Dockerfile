FROM python:3.11-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY ui ./ui
COPY .streamlit ./.streamlit

CMD streamlit run ui/chatbot.py --server.port=${PORT:-8501} --server.address=0.0.0.0 --server.headless=true
