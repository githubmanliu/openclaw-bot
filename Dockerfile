FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY openclaw_bot.py .

EXPOSE 8086

CMD ["python", "openclaw_bot.py"]