# Usage Guide

## Quick Start

1. **Start the server:**
   ```bash
   python run.py
   ```

2. **Open your browser:**
   Navigate to `http://localhost:8000`

3. **Upload your files:**
   - Upload the song you want to modify
   - Upload a reference voice sample (10-30 seconds recommended)

4. **Adjust settings (optional):**
   - Pitch Shift: Adjust if the reference voice is higher/lower pitched
   - Vocal Volume: Control the converted vocal loudness
   - Instrumental Volume: Control the background music loudness

5. **Process:**
   Click "Start Voice Cloning" and wait for processing

6. **Download:**
   Once complete, preview and download your result!

## How It Works

### 1. Audio Source Separation
The app uses **Demucs** (by Meta AI) to separate the song into:
- **Vocals track**: The singing voice
- **Instrumental track**: The background music

This separation ensures better voice conversion quality.

### 2. Voice Conversion
The app analyzes the reference voice and extracts:
- Pitch characteristics (F0)
- Timbre features (spectral envelope)
- Voice texture (MFCC)

Then applies these characteristics to the original vocals using **RVC-based conversion**.

### 3. Audio Mixing
The converted vocals are mixed back with the instrumental track, preserving:
- Original timing and rhythm
- Song structure
- Audio quality

## Best Practices

### Reference Voice Selection

**Good reference voice samples:**
- Clear voice with minimal background noise
- 10-30 seconds long
- Similar style to the song (singing if possible)
- Studio quality or high-quality recording

**Avoid:**
- Low-quality recordings
- Heavy background noise
- Multiple speakers
- Very short clips (<5 seconds)

### Song Selection

**Works best with:**
- Clear vocals
- Well-produced songs
- Pop, rock, R&B genres
- Songs with prominent lead vocals

**May have challenges with:**
- Heavy metal (distorted vocals)
- Rap (fast, complex delivery)
- Choir/harmony-heavy songs
- Lo-fi or heavily compressed audio

### Settings Guide

#### Pitch Shift
- **Positive values (+1 to +12)**: Make the voice higher
- **Negative values (-1 to -12)**: Make the voice lower
- **Use when**: Reference voice is different gender/age than original
- **Example**: Female → Male voice: try -6 to -12 semitones

#### Vocal Volume
- **100%**: Original vocal loudness
- **<100%**: Quieter vocals (background vocal effect)
- **>100%**: Louder vocals (lead vocal emphasis)
- **Recommended**: 90-110% for most songs

#### Instrumental Volume
- **100%**: Original instrumental loudness
- **<100%**: Create a karaoke-like effect
- **>100%**: Emphasize the music
- **Recommended**: 90-110% for balance

## Advanced Usage

### API Access

The service provides a REST API for programmatic access:

#### Upload Song
```bash
curl -X POST "http://localhost:8000/api/upload-song" \
  -F "file=@song.mp3"
```

#### Upload Reference
```bash
curl -X POST "http://localhost:8000/api/upload-reference" \
  -F "file=@reference.wav"
```

#### Process Audio
```bash
curl -X POST "http://localhost:8000/api/process" \
  -F "song_path=uploads/song_<id>.mp3" \
  -F "reference_path=uploads/reference_<id>.wav" \
  -F "pitch_shift=0" \
  -F "vocal_gain=1.0" \
  -F "instrumental_gain=1.0"
```

#### Check Status
```bash
curl "http://localhost:8000/api/status/<job_id>"
```

#### Download Result
```bash
curl "http://localhost:8000/api/download/<job_id>" -o result.wav
```

### Batch Processing

For processing multiple songs, use the API with a script:

```python
import requests

def process_song(song_path, reference_path):
    # Upload song
    with open(song_path, 'rb') as f:
        song_response = requests.post(
            'http://localhost:8000/api/upload-song',
            files={'file': f}
        )
    song_data = song_response.json()

    # Upload reference
    with open(reference_path, 'rb') as f:
        ref_response = requests.post(
            'http://localhost:8000/api/upload-reference',
            files={'file': f}
        )
    ref_data = ref_response.json()

    # Process
    process_response = requests.post(
        'http://localhost:8000/api/process',
        data={
            'song_path': song_data['path'],
            'reference_path': ref_data['path'],
            'pitch_shift': 0,
            'vocal_gain': 1.0,
            'instrumental_gain': 1.0
        }
    )
    job_data = process_response.json()

    return job_data['job_id']
```

## Troubleshooting

### "Processing failed at separation step"
- Check that the song file is valid
- Try converting to WAV format first
- Ensure enough disk space

### "Voice conversion quality is poor"
- Use a better quality reference voice
- Try adjusting pitch shift
- Ensure reference voice is similar style to original

### "Processing is very slow"
- Use GPU if available
- Process shorter audio clips
- Reduce sample rate (trade-off: quality)

### "Downloaded file won't play"
- Try converting WAV to MP3:
  ```bash
  ffmpeg -i result.wav -b:a 320k result.mp3
  ```

## Tips for Best Results

1. **High-quality inputs**: Use lossless formats (WAV, FLAC) when possible
2. **Clean reference**: Record in quiet environment or use professional recordings
3. **Similar styles**: Reference voice similar to original works best
4. **Experiment**: Try different pitch shift values
5. **Post-processing**: Use audio editing software for final touches

## Performance Expectations

### Processing Time (approximate)

**With GPU (NVIDIA RTX 3060+):**
- 3-minute song: ~2-4 minutes

**With CPU (modern i7/i9):**
- 3-minute song: ~8-15 minutes

### Quality Expectations

- Vocal separation: 90-95% accuracy
- Voice conversion: Depends heavily on reference quality
- Final mix: Professional quality with good inputs

## API Documentation

For complete API documentation with interactive testing, visit:
`http://localhost:8000/docs`

This provides:
- All available endpoints
- Request/response schemas
- Interactive API testing
- Example requests

## Examples

### Example 1: Female to Male Voice
```
Song: Female singer
Reference: Male voice sample
Settings:
  - Pitch Shift: -8
  - Vocal Gain: 105%
  - Instrumental Gain: 100%
```

### Example 2: Karaoke with Different Voice
```
Song: Any song
Reference: Your own voice
Settings:
  - Pitch Shift: 0 (or adjust to match)
  - Vocal Gain: 100%
  - Instrumental Gain: 95%
```

### Example 3: Celebrity Voice Cover
```
Song: Your song
Reference: Celebrity voice clip
Settings:
  - Pitch Shift: Auto (try 0 first)
  - Vocal Gain: 100%
  - Instrumental Gain: 100%
```

## Support

For issues, please check:
1. This usage guide
2. Installation guide
3. GitHub issues
4. API documentation at `/docs`
