FROM python:3.12-slim

WORKDIR /app

# Install dependencies first so Docker can cache this layer.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY factory ./factory
COPY app ./app
COPY data ./data
COPY run_factory.py .

# The API key is set at run time, never baked into the image.
ENV FACTORY_API_KEY=demo-key-change-me
ENV CLIENT_PACK=data/bluebird-travel

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
