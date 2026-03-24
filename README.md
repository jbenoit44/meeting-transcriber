# Meeting Transcriber

A simple web app that transcribes meeting recordings with speaker labels, powered by [AssemblyAI](https://www.assemblyai.com/).

## Supported formats

`m4a` · `mp4` · `mp3` · `wav` · `ogg` · `flac` · `webm` · `mov`

## Deploy on Render

1. Fork or clone this repo to your GitHub account
2. Go to [render.com](https://render.com) → **New** → **Web Service**
3. Connect your GitHub repo
4. Render will auto-detect `render.yaml` — just confirm the settings
5. Add your AssemblyAI API key as an environment variable:
   - Key: `ASSEMBLYAI_API_KEY`
   - Value: your key from [assemblyai.com](https://www.assemblyai.com)
6. Hit **Deploy**

## Run locally

```bash
pip install -r requirements.txt
export ASSEMBLYAI_API_KEY=your_key_here
uvicorn main:app --reload
```

Then open [http://localhost:8000](http://localhost:8000).
