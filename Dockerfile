# Python base
FROM python:3.12-slim

# Set working directory inside the container
WORKDIR /app

# Install system dependencies required for Scapy
RUN apt-get update && apt-get install -y libpcap-dev && rm -rf /var/lib/apt/lists/*

# Copy requirements first (Docker cache optimization)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY . .

# Expose the Prometheus metrics port
EXPOSE 9100

# Run the application
CMD ["python", "-m", "app.main"]