# Bajaj Health Datathon – Bill Extraction API

This is a reference implementation of the `/extract-bill-data` API required for the Bajaj Health Datathon.

## How to run locally

```bash
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Then test with:

```bash
curl -X POST "http://localhost:8000/extract-bill-data" \
  -H "Content-Type: application/json" \
  -d '{ "document": "https://hackrx.blob.core.windows.net/assets/datathon-III/sample_2.png" }'
```

## Deploy (example: Render)

1. Push this folder to a public GitHub repo.
2. Create a new **Web Service** on Render.
3. Select your repo.
4. Set:

- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `uvicorn main:app --host 0.0.0.0 --port 10000`

5. Once hosted, your public URL will look like:

`https://your-service-name.onrender.com/extract-bill-data`

Use that as the **Webhook URL** in the Datathon submissions page.