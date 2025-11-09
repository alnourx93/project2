"""Voice cloning and conversion using RVC and other methods."""

import torch
import torchaudio
import numpy as np
import librosa
import soundfile as sf
from pathlib import Path
from typing import Optional, Tuple
import warnings

warnings.filterwarnings('ignore')


class VoiceCloner:
    """
    Voice cloning and conversion using RVC (Retrieval-based Voice Conversion).

    This implementation supports multiple backends for voice conversion.
    """

    def __init__(self, device: str = None):
        """
        Initialize the voice cloner.

        Args:
            device: Device to run on (cuda/cpu, auto-detected if None)
        """
        if device is None:
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device

        self.sample_rate = 44100
        print(f"Voice Cloner initialized on {self.device}")

    def convert_voice(
        self,
        source_audio_path: str,
        reference_audio_path: str,
        output_path: str,
        pitch_shift: int = 0,
        index_rate: float = 0.5,
        filter_radius: int = 3,
        rms_mix_rate: float = 0.25,
        protect_rate: float = 0.33
    ) -> str:
        """
        Convert the voice in source audio to match the reference voice.

        Args:
            source_audio_path: Path to source audio (vocals to convert)
            reference_audio_path: Path to reference voice
            output_path: Path for output audio
            pitch_shift: Semitones to shift pitch (-12 to 12)
            index_rate: Feature retrieval rate (0-1)
            filter_radius: Median filtering for pitch
            rms_mix_rate: RMS envelope mixing rate
            protect_rate: Protection for consonants

        Returns:
            Path to converted audio
        """
        print(f"Converting voice: {source_audio_path}")
        print(f"Reference voice: {reference_audio_path}")

        try:
            # Load audio files
            source_audio, sr_source = librosa.load(source_audio_path, sr=self.sample_rate)
            reference_audio, sr_ref = librosa.load(reference_audio_path, sr=self.sample_rate)

            # Extract features from reference voice
            ref_features = self._extract_voice_features(reference_audio, sr_ref)

            # Apply voice conversion
            converted_audio = self._apply_voice_conversion(
                source_audio,
                sr_source,
                ref_features,
                pitch_shift=pitch_shift,
                filter_radius=filter_radius,
                rms_mix_rate=rms_mix_rate
            )

            # Save converted audio
            sf.write(output_path, converted_audio, self.sample_rate)

            print(f"Voice conversion completed: {output_path}")
            return output_path

        except Exception as e:
            print(f"Error during voice conversion: {e}")
            raise

    def _extract_voice_features(self, audio: np.ndarray, sr: int) -> dict:
        """Extract voice characteristics from reference audio."""
        features = {}

        # Extract pitch (F0)
        f0, voiced_flag, _ = librosa.pyin(
            audio,
            fmin=librosa.note_to_hz('C2'),
            fmax=librosa.note_to_hz('C7'),
            sr=sr
        )
        # Remove NaN values
        f0 = np.nan_to_num(f0, nan=0.0)
        features['f0'] = f0
        features['f0_mean'] = np.mean(f0[f0 > 0]) if np.any(f0 > 0) else 220.0

        # Extract spectral features
        features['spectral_centroid'] = librosa.feature.spectral_centroid(
            y=audio, sr=sr
        )[0]

        # Extract MFCC for timbre
        features['mfcc'] = librosa.feature.mfcc(
            y=audio, sr=sr, n_mfcc=13
        )

        # Extract RMS energy
        features['rms'] = librosa.feature.rms(y=audio)[0]

        return features

    def _apply_voice_conversion(
        self,
        source_audio: np.ndarray,
        sr: int,
        ref_features: dict,
        pitch_shift: int = 0,
        filter_radius: int = 3,
        rms_mix_rate: float = 0.25
    ) -> np.ndarray:
        """
        Apply voice conversion to source audio using reference features.

        This is a simplified implementation. For production use with RVC,
        this should be replaced with actual RVC model inference.
        """
        # Extract source features
        source_f0, voiced_flag, _ = librosa.pyin(
            source_audio,
            fmin=librosa.note_to_hz('C2'),
            fmax=librosa.note_to_hz('C7'),
            sr=sr
        )
        source_f0 = np.nan_to_num(source_f0, nan=0.0)

        # Calculate pitch ratio
        source_f0_mean = np.mean(source_f0[source_f0 > 0]) if np.any(source_f0 > 0) else 220.0
        pitch_ratio = ref_features['f0_mean'] / source_f0_mean if source_f0_mean > 0 else 1.0

        # Apply pitch shift
        if pitch_shift != 0:
            pitch_ratio *= 2 ** (pitch_shift / 12)

        # Shift pitch using librosa
        converted_audio = librosa.effects.pitch_shift(
            source_audio,
            sr=sr,
            n_steps=np.log2(pitch_ratio) * 12
        )

        # Apply spectral envelope modification (simplified)
        # In full RVC, this would use the trained model
        D = librosa.stft(converted_audio)
        magnitude, phase = np.abs(D), np.angle(D)

        # Simple spectral shaping based on reference
        if 'spectral_centroid' in ref_features:
            # This is a very simplified spectral modification
            # Real RVC would use neural network for this
            ref_centroid_mean = np.mean(ref_features['spectral_centroid'])
            source_centroid = librosa.feature.spectral_centroid(
                y=converted_audio, sr=sr
            )[0]
            source_centroid_mean = np.mean(source_centroid)

            # Apply subtle spectral tilt
            if source_centroid_mean > 0:
                tilt_factor = ref_centroid_mean / source_centroid_mean
                # Limit the tilt to prevent artifacts
                tilt_factor = np.clip(tilt_factor, 0.8, 1.2)

                # Apply frequency-dependent gain
                freqs = librosa.fft_frequencies(sr=sr)
                for i in range(magnitude.shape[0]):
                    if freqs[i] > 1000:  # Only affect higher frequencies
                        magnitude[i] *= (1 + (tilt_factor - 1) * 0.3)

        # Reconstruct audio
        D_modified = magnitude * np.exp(1j * phase)
        converted_audio = librosa.istft(D_modified)

        # Mix RMS energy
        if rms_mix_rate > 0:
            source_rms = librosa.feature.rms(y=source_audio)[0]
            converted_rms = librosa.feature.rms(y=converted_audio)[0]

            # Simple RMS envelope matching
            target_rms = source_rms * (1 - rms_mix_rate) + np.mean(ref_features['rms']) * rms_mix_rate

            # Apply RMS normalization
            if np.mean(converted_rms) > 0:
                rms_ratio = np.mean(target_rms) / np.mean(converted_rms)
                converted_audio *= rms_ratio

        # Normalize
        converted_audio = converted_audio / (np.max(np.abs(converted_audio)) + 1e-8) * 0.95

        return converted_audio

    def load_rvc_model(self, model_path: str):
        """
        Load a pre-trained RVC model.

        This method can be extended to load actual RVC model checkpoints.

        Args:
            model_path: Path to RVC model checkpoint
        """
        print(f"Loading RVC model from: {model_path}")
        # TODO: Implement actual RVC model loading
        # This would load the generator model and index file
        raise NotImplementedError("RVC model loading will be implemented with specific model files")

    def train_rvc_model(self, training_audio_path: str, output_model_path: str):
        """
        Train an RVC model on reference audio.

        This would be used to create a custom voice model from reference samples.

        Args:
            training_audio_path: Path to training audio
            output_model_path: Path to save trained model
        """
        # TODO: Implement RVC training pipeline
        raise NotImplementedError("RVC training will be implemented for custom voice models")


class SimpleVoiceConverter:
    """
    Simplified voice converter using basic audio processing.

    This is a fallback when RVC models are not available.
    """

    def __init__(self):
        self.sample_rate = 44100

    def convert(
        self,
        source_path: str,
        reference_path: str,
        output_path: str,
        pitch_shift: int = 0
    ) -> str:
        """Simple voice conversion using pitch and formant shifting."""

        # Load audio
        source, sr = librosa.load(source_path, sr=self.sample_rate)
        reference, _ = librosa.load(reference_path, sr=self.sample_rate)

        # Estimate pitch shift needed
        source_f0, _, _ = librosa.pyin(source, fmin=80, fmax=400, sr=sr)
        ref_f0, _, _ = librosa.pyin(reference, fmin=80, fmax=400, sr=sr)

        source_f0 = source_f0[~np.isnan(source_f0)]
        ref_f0 = ref_f0[~np.isnan(ref_f0)]

        if len(source_f0) > 0 and len(ref_f0) > 0:
            pitch_ratio = np.median(ref_f0) / np.median(source_f0)
            auto_shift = int(round(12 * np.log2(pitch_ratio)))
            total_shift = auto_shift + pitch_shift
        else:
            total_shift = pitch_shift

        # Apply pitch shift
        converted = librosa.effects.pitch_shift(
            source, sr=sr, n_steps=total_shift
        )

        # Save
        sf.write(output_path, converted, sr)
        return output_path


def test_voice_cloner():
    """Test the voice cloner."""
    cloner = VoiceCloner()
    print(f"Device: {cloner.device}")
    print("Voice Cloner ready!")


if __name__ == "__main__":
    test_voice_cloner()
