"""Audio processing utilities."""

import os
import uuid
import librosa
import soundfile as sf
import numpy as np
from pathlib import Path
from typing import Tuple, Optional


def generate_unique_id() -> str:
    """Generate a unique ID for file naming."""
    return str(uuid.uuid4())


def get_audio_duration(file_path: str) -> float:
    """Get duration of audio file in seconds."""
    duration = librosa.get_duration(path=file_path)
    return duration


def load_audio(file_path: str, sr: int = 44100) -> Tuple[np.ndarray, int]:
    """
    Load audio file.

    Args:
        file_path: Path to audio file
        sr: Target sample rate

    Returns:
        Tuple of (audio_data, sample_rate)
    """
    audio, sample_rate = librosa.load(file_path, sr=sr, mono=False)
    return audio, sample_rate


def save_audio(audio: np.ndarray, file_path: str, sr: int = 44100):
    """
    Save audio to file.

    Args:
        audio: Audio data
        file_path: Output file path
        sr: Sample rate
    """
    sf.write(file_path, audio.T if audio.ndim > 1 else audio, sr)


def normalize_audio(audio: np.ndarray, target_db: float = -20.0) -> np.ndarray:
    """
    Normalize audio to target dB level.

    Args:
        audio: Input audio
        target_db: Target dB level

    Returns:
        Normalized audio
    """
    # Calculate current RMS
    rms = np.sqrt(np.mean(audio ** 2))

    # Calculate target RMS from dB
    target_rms = 10 ** (target_db / 20)

    # Normalize
    if rms > 0:
        audio = audio * (target_rms / rms)

    # Clip to prevent distortion
    audio = np.clip(audio, -1.0, 1.0)

    return audio


def mix_audio(vocals_path: str, instrumental_path: str, output_path: str,
              vocal_gain: float = 1.0, instrumental_gain: float = 1.0) -> str:
    """
    Mix vocals and instrumental tracks.

    Args:
        vocals_path: Path to vocals audio
        instrumental_path: Path to instrumental audio
        output_path: Path for output mixed audio
        vocal_gain: Gain for vocals (1.0 = no change)
        instrumental_gain: Gain for instrumental (1.0 = no change)

    Returns:
        Path to mixed audio file
    """
    # Load both tracks
    vocals, sr_v = librosa.load(vocals_path, sr=44100, mono=False)
    instrumental, sr_i = librosa.load(instrumental_path, sr=44100, mono=False)

    # Ensure same sample rate
    if sr_v != sr_i:
        instrumental = librosa.resample(instrumental, orig_sr=sr_i, target_sr=sr_v)
        sr_i = sr_v

    # Ensure both are same shape (stereo or mono)
    if vocals.ndim == 1 and instrumental.ndim == 2:
        vocals = np.stack([vocals, vocals])
    elif vocals.ndim == 2 and instrumental.ndim == 1:
        instrumental = np.stack([instrumental, instrumental])

    # Make them the same length
    min_length = min(vocals.shape[-1], instrumental.shape[-1])
    vocals = vocals[..., :min_length]
    instrumental = instrumental[..., :min_length]

    # Apply gain
    vocals = vocals * vocal_gain
    instrumental = instrumental * instrumental_gain

    # Mix
    mixed = vocals + instrumental

    # Normalize to prevent clipping
    max_val = np.abs(mixed).max()
    if max_val > 1.0:
        mixed = mixed / max_val * 0.95

    # Save
    save_audio(mixed, output_path, sr_v)

    return output_path


def convert_to_wav(input_path: str, output_path: Optional[str] = None, sr: int = 44100) -> str:
    """
    Convert audio file to WAV format.

    Args:
        input_path: Input audio file
        output_path: Output WAV file path (auto-generated if None)
        sr: Target sample rate

    Returns:
        Path to WAV file
    """
    if output_path is None:
        output_path = str(Path(input_path).with_suffix('.wav'))

    audio, sample_rate = load_audio(input_path, sr=sr)
    save_audio(audio, output_path, sample_rate)

    return output_path


def ensure_dir_exists(dir_path: str):
    """Ensure directory exists, create if not."""
    Path(dir_path).mkdir(parents=True, exist_ok=True)


def cleanup_file(file_path: str):
    """Safely remove a file if it exists."""
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
    except Exception as e:
        print(f"Error removing file {file_path}: {e}")


def get_file_size_mb(file_path: str) -> float:
    """Get file size in megabytes."""
    return os.path.getsize(file_path) / (1024 * 1024)
