# Lightweight official Python base image
FROM python:3.11-slim

# Set environment variables so Python outputs logs immediately and skips .pyc files
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    EXPENSE_DB_PATH=/app/data/expenses.db

# Set the working directory inside the container
WORKDIR /app

# Install Python dependencies first (improves Docker layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application source code
COPY . .

# Create data directory for SQLite persistence
RUN mkdir -p /app/data

# Expose Flask's default port
EXPOSE 5000

# Run the Flask development server accessible from outside the container
CMD ["python", "app.py"]
