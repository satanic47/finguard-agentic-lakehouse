FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PORT=8080
ENV FINGUARD_MODE=local

EXPOSE 8080
CMD ["streamlit", "run", "app/command_center.py", "--server.port=8080", "--server.address=0.0.0.0"]
