"""
Voice Agent - IMPROVED VERSION
Uses OpenAI Whisper API for better accuracy + Google Speech Recognition fallback
"""
import speech_recognition as sr
import logging
from typing import Dict, Any
from pathlib import Path
from openai import OpenAI

logger = logging.getLogger(__name__)


class RealtimeVoiceAgent:
    """
    Enhanced Voice Agent with Whisper API support
    Better Urdu/Roman Urdu recognition + Real-time capability
    """
    
    def __init__(self, openai_api_key: str = None):
        """
        Initialize voice agent
        
        Args:
            openai_api_key: OpenAI API key for Whisper (optional, falls back to Google SR)
        """
        self.recognizer = sr.Recognizer()
        self.openai_client = OpenAI(api_key=openai_api_key) if openai_api_key else None
        
        # Optimized settings for better recognition
        self.recognizer.energy_threshold = 3000  # Lower = more sensitive
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 1.2  # Faster response
        self.recognizer.phrase_threshold = 0.3
        self.recognizer.non_speaking_duration = 0.5
        
        logger.info(f"RealtimeVoiceAgent initialized (Whisper: {'✓' if self.openai_client else '✗'})")
    
    def transcribe_audio_file(self, audio_file_path: str, language: str = 'ur-PK') -> Dict[str, Any]:
        """
        Transcribe audio file using Whisper API (primary) or Google SR (fallback)
        
        Args:
            audio_file_path: Path to audio file
            language: Language code ('ur-PK', 'en-US')
            
        Returns:
            {"success": bool, "text": str, "error": str, "method": str}
        """
        audio_path = Path(audio_file_path)
        
        if not audio_path.exists():
            return {
                "success": False,
                "text": "",
                "error": f"File not found: {audio_file_path}",
                "method": "none"
            }
        
        # Try Whisper API first (best accuracy)
        if self.openai_client:
            result = self._transcribe_with_whisper(audio_path, language)
            if result["success"]:
                return result
            
            logger.warning(f"Whisper failed: {result['error']}. Trying Google SR...")
        
        # Fallback to Google Speech Recognition
        return self._transcribe_with_google(audio_path, language)
    
    def _transcribe_with_whisper(self, audio_path: Path, language: str) -> Dict[str, Any]:
        """
        Transcribe using OpenAI Whisper API
        Better for Urdu, Roman Urdu, and noisy environments
        """
        try:
            # Whisper language code mapping
            whisper_lang = 'ur' if language.startswith('ur') else 'en'
            
            logger.info(f"Transcribing with Whisper API (lang: {whisper_lang})...")
            
            with open(audio_path, 'rb') as audio_file:
                transcript = self.openai_client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file,
                    language=whisper_lang,
                    response_format="text"  # Plain text response
                )
            
            text = transcript.strip()
            logger.info(f"✓ Whisper: '{text}'")
            
            return {
                "success": True,
                "text": text,
                "error": None,
                "method": "whisper"
            }
        
        except Exception as e:
            error = f"Whisper API error: {str(e)}"
            logger.error(error)
            return {
                "success": False,
                "text": "",
                "error": error,
                "method": "whisper"
            }
    
    def _transcribe_with_google(self, audio_path: Path, language: str) -> Dict[str, Any]:
        """
        Fallback: Google Speech Recognition
        Free but less accurate for Urdu
        """
        try:
            with sr.AudioFile(str(audio_path)) as source:
                logger.info(f"Loading audio with Google SR...")
                
                # Adjust for ambient noise
                self.recognizer.adjust_for_ambient_noise(source, duration=0.3)
                
                # Record audio
                audio = self.recognizer.record(source)
            
            # Transcribe
            logger.info("Transcribing with Google SR...")
            text = self.recognizer.recognize_google(
                audio,
                language=language,
                show_all=False
            )
            
            logger.info(f"✓ Google SR: '{text}'")
            
            return {
                "success": True,
                "text": text,
                "error": None,
                "method": "google"
            }
        
        except sr.UnknownValueError:
            error = "Could not understand audio"
            logger.warning(error)
            return {
                "success": False,
                "text": "",
                "error": error,
                "method": "google"
            }
        
        except sr.RequestError as e:
            error = f"Google SR error: {str(e)}"
            logger.error(error)
            return {
                "success": False,
                "text": "",
                "error": error,
                "method": "google"
            }
        
        except Exception as e:
            error = f"Transcription error: {str(e)}"
            logger.exception(error)
            return {
                "success": False,
                "text": "",
                "error": error,
                "method": "google"
            }
    
    def listen_from_microphone(
        self, 
        language: str = 'ur-PK', 
        timeout: int = 10,
        phrase_time_limit: int = 15
    ) -> Dict[str, Any]:
        """
        Real-time microphone listening
        Optimized for quick responses
        
        Args:
            language: Language code
            timeout: Max seconds to wait for speech
            phrase_time_limit: Max seconds for one phrase
            
        Returns:
            {"success": bool, "text": str, "error": str, "method": str}
        """
        try:
            with sr.Microphone() as source:
                logger.info("🎤 Listening...")
                
                # Quick noise adjustment
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                
                # Listen with timeout
                audio = self.recognizer.listen(
                    source,
                    timeout=timeout,
                    phrase_time_limit=phrase_time_limit
                )
            
            # Try Whisper first if available
            if self.openai_client:
                try:
                    # Save temporary file for Whisper
                    import tempfile
                    import wave
                    
                    temp_path = Path(tempfile.gettempdir()) / "temp_audio.wav"
                    
                    # Save audio data as WAV
                    with wave.open(str(temp_path), 'wb') as wav_file:
                        wav_file.setnchannels(1)
                        wav_file.setsampwidth(audio.sample_width)
                        wav_file.setframerate(audio.sample_rate)
                        wav_file.writeframes(audio.get_wav_data())
                    
                    # Transcribe with Whisper
                    result = self._transcribe_with_whisper(temp_path, language)
                    
                    # Cleanup
                    temp_path.unlink(missing_ok=True)
                    
                    if result["success"]:
                        return result
                    
                    logger.warning("Whisper failed, using Google SR...")
                
                except Exception as e:
                    logger.warning(f"Whisper processing failed: {e}")
            
            # Fallback to Google SR
            text = self.recognizer.recognize_google(
                audio,
                language=language,
                show_all=False
            )
            
            logger.info(f"✓ Microphone: '{text}'")
            
            return {
                "success": True,
                "text": text,
                "error": None,
                "method": "google-mic"
            }
        
        except sr.WaitTimeoutError:
            error = "No speech detected"
            logger.warning(error)
            return {
                "success": False,
                "text": "",
                "error": error,
                "method": "microphone"
            }
        
        except sr.UnknownValueError:
            error = "Could not understand speech"
            logger.warning(error)
            return {
                "success": False,
                "text": "",
                "error": error,
                "method": "microphone"
            }
        
        except Exception as e:
            error = f"Microphone error: {str(e)}"
            logger.exception(error)
            return {
                "success": False,
                "text": "",
                "error": error,
                "method": "microphone"
            }