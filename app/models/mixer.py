"""Audio mixing for combining vocals and instrumentals."""

import librosa
import soundfile as sf
import numpy as np
from pathlib import Path
from typing import Optional, Tuple


class AudioMixer:
    """Mix vocals and instrumental tracks."""

    def __init__(self, sample_rate: int = 44100):
        """
        Initialize the mixer.

        Args:
            sample_rate: Target sample rate for mixing
        """
        self.sample_rate = sample_rate
        print(f"Audio Mixer initialized with sample rate: {sample_rate}")

    def mix(
        self,
        vocals_path: str,
        instrumental_path: str,
        output_path: str,
        vocal_gain: float = 1.0,
        instrumental_gain: float = 1.0,
        normalize: bool = True
    ) -> str:
        """
        Mix vocals and instrumental tracks.

        Args:
            vocals_path: Path to vocals audio
            instrumental_path: Path to instrumental audio
            output_path: Path for output mixed audio
            vocal_gain: Gain for vocals (1.0 = no change, <1.0 quieter, >1.0 louder)
            instrumental_gain: Gain for instrumental
            normalize: Whether to normalize output to prevent clipping

        Returns:
            Path to mixed audio file
        """
        print(f"Mixing vocals: {vocals_path}")
        print(f"With instrumental: {instrumental_path}")

        # Load both tracks
        vocals, sr_v = librosa.load(vocals_path, sr=self.sample_rate, mono=False)
        instrumental, sr_i = librosa.load(instrumental_path, sr=self.sample_rate, mono=False)

        # Ensure both tracks are at the same sample rate
        if sr_v != self.sample_rate:
            vocals = librosa.resample(vocals, orig_sr=sr_v, target_sr=self.sample_rate)

        if sr_i != self.sample_rate:
            instrumental = librosa.resample(instrumental, orig_sr=sr_i, target_sr=self.sample_rate)

        # Handle stereo/mono matching
        vocals = self._ensure_stereo(vocals)
        instrumental = self._ensure_stereo(instrumental)

        # Make both tracks the same length
        min_length = min(vocals.shape[1], instrumental.shape[1])
        vocals = vocals[:, :min_length]
        instrumental = instrumental[:, :min_length]

        # Apply gain
        vocals = vocals * vocal_gain
        instrumental = instrumental * instrumental_gain

        # Mix
        mixed = vocals + instrumental

        # Normalize to prevent clipping
        if normalize:
            max_val = np.abs(mixed).max()
            if max_val > 1.0:
                mixed = mixed / max_val * 0.95  # Leave some headroom
                print(f"Normalized audio (peak: {max_val:.2f})")

        # Save
        sf.write(output_path, mixed.T, self.sample_rate)
        print(f"Mixed audio saved to: {output_path}")

        return output_path

    def mix_multiple(
        self,
        tracks: list,
        output_path: str,
        gains: Optional[list] = None,
        normalize: bool = True
    ) -> str:
        """
        Mix multiple audio tracks together.

        Args:
            tracks: List of audio file paths
            output_path: Path for output mixed audio
            gains: List of gain values for each track (None = all 1.0)
            normalize: Whether to normalize output

        Returns:
            Path to mixed audio file
        """
        if not tracks:
            raise ValueError("No tracks provided for mixing")

        if gains is None:
            gains = [1.0] * len(tracks)

        if len(gains) != len(tracks):
            raise ValueError("Number of gains must match number of tracks")

        # Load all tracks
        audio_tracks = []
        max_length = 0

        for track_path in tracks:
            audio, sr = librosa.load(track_path, sr=self.sample_rate, mono=False)
            audio = self._ensure_stereo(audio)
            audio_tracks.append(audio)
            max_length = max(max_length, audio.shape[1])

        # Pad all tracks to same length and apply gains
        mixed = np.zeros((2, max_length))

        for audio, gain in zip(audio_tracks, gains):
            # Pad if necessary
            if audio.shape[1] < max_length:
                padding = max_length - audio.shape[1]
                audio = np.pad(audio, ((0, 0), (0, padding)), mode='constant')

            # Add to mix with gain
            mixed += audio * gain

        # Normalize
        if normalize:
            max_val = np.abs(mixed).max()
            if max_val > 1.0:
                mixed = mixed / max_val * 0.95

        # Save
        sf.write(output_path, mixed.T, self.sample_rate)
        print(f"Mixed {len(tracks)} tracks to: {output_path}")

        return output_path

    def adjust_volume(
        self,
        input_path: str,
        output_path: str,
        gain_db: float
    ) -> str:
        """
        Adjust volume of an audio file.

        Args:
            input_path: Input audio file
            output_path: Output audio file
            gain_db: Gain in decibels (positive = louder, negative = quieter)

        Returns:
            Path to output file
        """
        # Load audio
        audio, sr = librosa.load(input_path, sr=self.sample_rate, mono=False)

        # Convert dB to linear gain
        gain_linear = 10 ** (gain_db / 20)

        # Apply gain
        audio = audio * gain_linear

        # Prevent clipping
        max_val = np.abs(audio).max()
        if max_val > 1.0:
            audio = audio / max_val * 0.95

        # Save
        sf.write(output_path, audio.T if audio.ndim > 1 else audio, sr)

        return output_path

    def _ensure_stereo(self, audio: np.ndarray) -> np.ndarray:
        """
        Ensure audio is stereo (2 channels).

        Args:
            audio: Input audio (mono or stereo)

        Returns:
            Stereo audio
        """
        if audio.ndim == 1:
            # Mono to stereo
            return np.stack([audio, audio])
        elif audio.shape[0] == 1:
            # Single channel to stereo
            return np.vstack([audio, audio])
        else:
            # Already stereo
            return audio

    def _ensure_mono(self, audio: np.ndarray) -> np.ndarray:
        """
        Ensure audio is mono (1 channel).

        Args:
            audio: Input audio (mono or stereo)

        Returns:
            Mono audio
        """
        if audio.ndim == 2:
            # Stereo to mono
            return audio.mean(axis=0)
        else:
            return audio

    def fade_in(
        self,
        input_path: str,
        output_path: str,
        duration: float = 2.0
    ) -> str:
        """
        Apply fade-in effect.

        Args:
            input_path: Input audio file
            output_path: Output audio file
            duration: Fade duration in seconds

        Returns:
            Path to output file
        """
        audio, sr = librosa.load(input_path, sr=self.sample_rate, mono=False)
        fade_samples = int(duration * sr)

        # Create fade curve
        fade_curve = np.linspace(0, 1, fade_samples)

        # Apply fade
        if audio.ndim == 1:
            audio[:fade_samples] *= fade_curve
        else:
            audio[:, :fade_samples] *= fade_curve

        # Save
        sf.write(output_path, audio.T if audio.ndim > 1 else audio, sr)

        return output_path

    def fade_out(
        self,
        input_path: str,
        output_path: str,
        duration: float = 2.0
    ) -> str:
        """
        Apply fade-out effect.

        Args:
            input_path: Input audio file
            output_path: Output audio file
            duration: Fade duration in seconds

        Returns:
            Path to output file
        """
        audio, sr = librosa.load(input_path, sr=self.sample_rate, mono=False)
        fade_samples = int(duration * sr)

        # Create fade curve
        fade_curve = np.linspace(1, 0, fade_samples)

        # Apply fade
        if audio.ndim == 1:
            audio[-fade_samples:] *= fade_curve
        else:
            audio[:, -fade_samples:] *= fade_curve

        # Save
        sf.write(output_path, audio.T if audio.ndim > 1 else audio, sr)

        return output_path


def test_mixer():
    """Test the mixer."""
    mixer = AudioMixer()
    print(f"Sample rate: {mixer.sample_rate}")
    print("Audio Mixer ready!")


if __name__ == "__main__":
    test_mixer()
