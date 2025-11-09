# 🎵 Voice & Song Cloning Web Service

A powerful web service for voice cloning and singer voice replacement in songs using AI.

## Features

- **Audio Source Separation**: Separates vocals from instrumental tracks using Demucs
- **Voice Cloning**: Converts singing voice to match a reference voice using RVC (Retrieval-based Voice Conversion)
- **Automatic Mixing**: Combines the converted vocals with the original instrumental
- **Web Interface**: Easy-to-use web UI for uploading and processing songs
- **REST API**: Programmatic access for automation

## How It Works

1. Upload a song (MP3, WAV, FLAC)
2. AI separates vocals from instrumental track
3. Upload a reference voice sample
4. AI converts the original vocals to match the reference voice
5. Download your new song with the replaced voice

## Tech Stack

- **Backend**: FastAPI (Python)
- **Source Separation**: Demucs (Meta AI)
- **Voice Conversion**: RVC (Retrieval-based Voice Conversion)
- **Audio Processing**: librosa, soundfile, pydub
- **Frontend**: HTML, CSS, JavaScript

## Installation

1. Clone the repository:
```bash
git clone <repo-url>
cd project2
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Download pre-trained models (automatic on first run)

## Usage

1. Start the server:
```bash
python run.py
```

2. Open your browser to `http://localhost:8000`

3. Upload your song and reference voice, then process!

## API Endpoints

- `POST /api/upload-song` - Upload a song file
- `POST /api/upload-reference` - Upload a reference voice
- `POST /api/process` - Process the song with voice conversion
- `GET /api/download/{file_id}` - Download the processed song
- `GET /api/status/{job_id}` - Check processing status

## Requirements

- Python 3.8+
- 8GB+ RAM recommended
- GPU optional (CPU works but slower)

## License

MIT License

## Credits

- Demucs by Meta AI
- RVC by the RVC community
