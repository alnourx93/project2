"""Audio source separation using Demucs."""

import torch
import torchaudio
import soundfile as sf
from pathlib import Path
from typing import Dict, Tuple
import subprocess
import os


class AudioSeparator:
    """Separates vocals and instrumentals from audio using Demucs."""

    def __init__(self, model_name: str = "htdemucs", device: str = None):
        """
        Initialize the separator.

        Args:
            model_name: Demucs model to use (htdemucs, htdemucs_ft, mdx_extra)
            device: Device to run on (cuda/cpu, auto-detected if None)
        """
        self.model_name = model_name

        if device is None:
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device

        print(f"Audio Separator initialized with {model_name} on {self.device}")

    def separate(self, input_path: str, output_dir: str) -> Dict[str, str]:
        """
        Separate audio into vocals and instrumental.

        Args:
            input_path: Path to input audio file
            output_dir: Directory to save separated tracks

        Returns:
            Dictionary with paths to separated tracks:
            {
                'vocals': path_to_vocals,
                'instrumental': path_to_instrumental,
                'bass': path_to_bass,  # optional
                'drums': path_to_drums,  # optional
                'other': path_to_other  # optional
            }
        """
        print(f"Separating audio: {input_path}")

        # Ensure output directory exists
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        # Build demucs command
        cmd = [
            "python", "-m", "demucs",
            "--two-stems", "vocals",  # Only separate vocals and instrumental
            "-n", self.model_name,
            "--out", output_dir,
            input_path
        ]

        # Add device flag
        if self.device == "cpu":
            cmd.insert(3, "--cpu")

        # Run demucs
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True
            )
            print("Separation completed successfully")
        except subprocess.CalledProcessError as e:
            print(f"Error during separation: {e.stderr}")
            raise RuntimeError(f"Demucs separation failed: {e.stderr}")

        # Find the output files
        # Demucs creates: output_dir/model_name/song_name/vocals.wav and no_vocals.wav
        input_name = Path(input_path).stem
        base_path = Path(output_dir) / self.model_name / input_name

        vocals_path = base_path / "vocals.wav"
        instrumental_path = base_path / "no_vocals.wav"

        if not vocals_path.exists():
            raise FileNotFoundError(f"Vocals file not found: {vocals_path}")
        if not instrumental_path.exists():
            raise FileNotFoundError(f"Instrumental file not found: {instrumental_path}")

        result = {
            'vocals': str(vocals_path),
            'instrumental': str(instrumental_path)
        }

        print(f"Separated tracks saved to: {base_path}")
        return result

    def separate_full(self, input_path: str, output_dir: str) -> Dict[str, str]:
        """
        Separate audio into all stems (vocals, bass, drums, other).

        Args:
            input_path: Path to input audio file
            output_dir: Directory to save separated tracks

        Returns:
            Dictionary with paths to all separated tracks
        """
        print(f"Separating audio (full stems): {input_path}")

        # Ensure output directory exists
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        # Build demucs command (4-stem separation)
        cmd = [
            "python", "-m", "demucs",
            "-n", self.model_name,
            "--out", output_dir,
            input_path
        ]

        # Add device flag
        if self.device == "cpu":
            cmd.insert(3, "--cpu")

        # Run demucs
        try:
            subprocess.run(cmd, capture_output=True, text=True, check=True)
            print("Full separation completed successfully")
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"Demucs separation failed: {e.stderr}")

        # Find the output files
        input_name = Path(input_path).stem
        base_path = Path(output_dir) / self.model_name / input_name

        result = {
            'vocals': str(base_path / "vocals.wav"),
            'bass': str(base_path / "bass.wav"),
            'drums': str(base_path / "drums.wav"),
            'other': str(base_path / "other.wav")
        }

        # Create instrumental by mixing non-vocal stems
        instrumental_path = base_path / "instrumental.wav"
        self._mix_stems(
            [result['bass'], result['drums'], result['other']],
            str(instrumental_path)
        )
        result['instrumental'] = str(instrumental_path)

        return result

    def _mix_stems(self, stem_paths: list, output_path: str):
        """Mix multiple audio stems into one file."""
        # Load all stems
        stems = []
        sr = None

        for path in stem_paths:
            audio, sample_rate = torchaudio.load(path)
            stems.append(audio)
            if sr is None:
                sr = sample_rate

        # Sum all stems
        mixed = torch.stack(stems).sum(dim=0)

        # Save using soundfile to avoid torchcodec dependency
        # Convert from torch tensor to numpy and transpose if needed
        mixed_np = mixed.numpy()
        if mixed_np.ndim > 1:
            mixed_np = mixed_np.T  # soundfile expects (samples, channels)
        sf.write(output_path, mixed_np, sr)


def test_separator():
    """Test the separator with a sample file."""
    separator = AudioSeparator()
    print(f"Device: {separator.device}")
    print(f"Model: {separator.model_name}")
    print("Separator ready!")


if __name__ == "__main__":
    test_separator()
