FROM python:3.11

WORKDIR /app

# VULNERABILITY: secrets baked into image layers via ENV
ENV DB_PASSWORD="SuperSecretPass_2024!"
ENV API_KEY="sk-live-4f3c2b1a0987654321fedcba"
ENV AWS_SECRET_ACCESS_KEY="wJalrXUtnFEMI/K7MDENG/bPxRfiCY"

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 5000
CMD ["python", "app.py"]
