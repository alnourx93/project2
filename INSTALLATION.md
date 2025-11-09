# Installation Guide

## Prerequisites

- Python 3.8 or higher
- 8GB+ RAM recommended
- GPU with CUDA support (optional, but recommended for faster processing)

## Step 1: Clone the Repository

```bash
git clone <repository-url>
cd project2
```

## Step 2: Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Linux/Mac:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

## Step 3: Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### Troubleshooting Installation

**If you have a GPU with CUDA:**
```bash
# Install PyTorch with CUDA support
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu118
```

**If you only have CPU:**
```bash
# Install PyTorch CPU version
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
```

**For FFmpeg (required for audio processing):**

On Linux (Ubuntu/Debian):
```bash
sudo apt-get update
sudo apt-get install ffmpeg
```

On macOS:
```bash
brew install ffmpeg
```

On Windows:
- Download from: https://ffmpeg.org/download.html
- Add to system PATH

## Step 4: Verify Installation

```bash
# Test if models can be loaded
python -c "from app.models.separator import test_separator; test_separator()"
python -c "from app.models.voice_cloner import test_voice_cloner; test_voice_cloner()"
python -c "from app.models.mixer import test_mixer; test_mixer()"
```

## Step 5: Run the Application

```bash
python run.py
```

The application will be available at: `http://localhost:8000`

## Optional: Download Pre-trained Models

The Demucs model will be downloaded automatically on first use. To download it manually:

```bash
python -m demucs -n htdemucs --help
```

## Configuration

Copy `.env.example` to `.env` and adjust settings as needed:

```bash
cp .env.example .env
```

Edit `.env` to customize:
- Server host and port
- Device (cuda/cpu)
- Model selection
- Upload limits

## Verifying GPU Support

Check if PyTorch can use your GPU:

```bash
python -c "import torch; print('CUDA available:', torch.cuda.is_available()); print('Device:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"
```

## Common Issues

### Issue: "No module named 'app'"

**Solution:** Make sure you're running from the project root directory.

### Issue: "CUDA out of memory"

**Solution:** Process shorter audio files or switch to CPU mode in `.env`:
```
DEVICE=cpu
```

### Issue: "FFmpeg not found"

**Solution:** Install FFmpeg following the instructions in Step 3.

### Issue: Import errors for audio libraries

**Solution:** Reinstall audio processing libraries:
```bash
pip install --force-reinstall librosa soundfile
```

## Performance Tips

1. **Use GPU**: Processing is 5-10x faster with GPU
2. **Shorter clips**: Start with shorter audio files for testing
3. **Sample rate**: Lower sample rates process faster but with reduced quality
4. **Model choice**: `htdemucs` is best quality but slower, try `mdx` for faster results

## Next Steps

After installation:
1. Open your browser to `http://localhost:8000`
2. Upload a song
3. Upload a reference voice
4. Click "Start Voice Cloning"
5. Download your result!

For API documentation, visit: `http://localhost:8000/docs`
