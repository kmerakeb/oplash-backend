# learning/tts/model_manager.py
"""
TTS Model Manager with Lazy Loading and Singleton Pattern
=========================================================
Prevents multiple model instances and handles failures gracefully.
"""
import os
import torch
import logging
from threading import Lock
from typing import Optional
from django.conf import settings
from django.core.cache import cache
from TTS.api import TTS

logger = logging.getLogger(__name__)


class TTSModelManager:
    """
    Singleton manager for TTS models with lazy loading and caching.
    
    Features:
    - Lazy loading (model loaded only when needed)
    - Thread-safe singleton pattern
    - Graceful error handling
    - Model status caching
    - Memory management
    """
    
    _instance: Optional['TTSModelManager'] = None
    _lock = Lock()
    _model: Optional[TTS] = None
    _device: Optional[str] = None
    _model_loaded = False
    _initialization_failed = False
    
    def __new__(cls):
        """Ensure only one instance exists (Singleton pattern)."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize device selection on first instantiation."""
        if not self._model_loaded and not self._initialization_failed:
            self._initialize_device()
    
    def _initialize_device(self):
        """
        Determine the best device for inference.
        Priority: CUDA > MPS (Apple Silicon) > CPU
        """
        try:
            if torch.cuda.is_available():
                self._device = "cuda"
                gpu_name = torch.cuda.get_device_name(0)
                logger.info(f"TTS: Using CUDA GPU ({gpu_name})")
            elif hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
                self._device = "mps"
                logger.info("TTS: Using Apple MPS (Metal Performance Shaders)")
            else:
                self._device = "cpu"
                logger.warning("TTS: Using CPU (inference will be slower)")
        except Exception as e:
            logger.error(f"Device initialization failed: {e}")
            self._device = "cpu"
    
    def _validate_model_files(self, model_path: str, config_path: str, 
                            speakers_path: str) -> bool:
        """
        Validate that all required model files exist.
        
        Args:
            model_path: Path to model checkpoint
            config_path: Path to config.json
            speakers_path: Path to speakers.pth
            
        Returns:
            bool: True if all files exist
        """
        missing_files = []
        
        for path, name in [
            (model_path, "model checkpoint"),
            (config_path, "config file"),
            (speakers_path, "speakers file")
        ]:
            if not os.path.exists(path):
                missing_files.append(f"{name} at {path}")
        
        if missing_files:
            logger.error(f"TTS model files missing: {', '.join(missing_files)}")
            return False
        
        return True
    
    def load_model(self, force_reload: bool = False) -> bool:
        """
        Load TTS model on-demand with error handling.
        
        Args:
            force_reload: Force reload even if already loaded
            
        Returns:
            bool: True if model loaded successfully
        """
        # Return early if already loaded and not forcing reload
        if self._model_loaded and not force_reload:
            logger.debug("TTS model already loaded")
            return True
        
        # Don't retry if initialization previously failed
        if self._initialization_failed and not force_reload:
            logger.warning("TTS model initialization previously failed. Skipping retry.")
            return False
        
        with self._lock:
            try:
                # Construct paths
                model_dir = os.path.join(
                    settings.BASE_DIR, "learning", "tts", "models", "coqui-vits"
                )
                model_path = os.path.join(model_dir, "checkpoint_390000.pth")
                config_path = os.path.join(model_dir, "config.json")
                speakers_path = os.path.join(model_dir, "speakers.pth")
                
                # Validate file existence
                if not self._validate_model_files(model_path, config_path, speakers_path):
                    self._initialization_failed = True
                    cache.set('tts_model_loaded', False, timeout=300)
                    return False
                
                logger.info("Loading TTS model... This may take a minute.")
                
                # Load model
                self._model = TTS(
                    model_path=model_path,
                    config_path=config_path
                ).to(self._device)
                
                # Load speaker embeddings
                if hasattr(self._model, "load_speaker_embedding"):
                    self._model.load_speaker_embedding(speakers_path)
                    logger.debug("Speaker embeddings loaded")
                elif hasattr(self._model, "load_speakers"):
                    self._model.load_speakers(speakers_path)
                    logger.debug("Speakers loaded (legacy method)")
                else:
                    logger.warning(
                        "Model does not support speaker loading methods. "
                        "Ensure config.json references speakers.pth."
                    )
                
                # Set model to eval mode for inference
                if hasattr(self._model, 'eval'):
                    self._model.eval()
                
                self._model_loaded = True
                self._initialization_failed = False
                
                logger.info(f"TTS model loaded successfully on {self._device}")
                
                # Cache model status indefinitely
                cache.set('tts_model_loaded', True, timeout=None)
                cache.set('tts_model_device', self._device, timeout=None)
                
                return True
                
            except Exception as e:
                logger.error(f"Failed to load TTS model: {e}", exc_info=True)
                self._model_loaded = False
                self._initialization_failed = True
                
                # Cache failure for 5 minutes to avoid repeated attempts
                cache.set('tts_model_loaded', False, timeout=300)
                
                return False
    
    def get_model(self) -> Optional[TTS]:
        """
        Get the TTS model instance, loading if necessary.
        
        Returns:
            TTS model instance or None if loading failed
        """
        if not self._model_loaded:
            if not self.load_model():
                return None
        return self._model
    
    def is_ready(self) -> bool:
        """
        Check if model is ready for inference.
        
        Returns:
            bool: True if model is loaded and ready
        """
        return self._model_loaded and self._model is not None
    
    def get_device(self) -> Optional[str]:
        """
        Get the device being used for inference.
        
        Returns:
            str: Device name ('cuda', 'mps', or 'cpu')
        """
        return self._device
    
    def unload_model(self):
        """
        Unload model from memory.
        Useful for maintenance, updates, or memory management.
        """
        with self._lock:
            if self._model is not None:
                try:
                    del self._model
                    self._model = None
                    self._model_loaded = False
                    self._initialization_failed = False
                    
                    # Clear GPU cache if using CUDA
                    if self._device == 'cuda' and torch.cuda.is_available():
                        torch.cuda.empty_cache()
                        logger.info("CUDA cache cleared")
                    
                    logger.info("TTS model unloaded from memory")
                    
                    # Update cache
                    cache.delete('tts_model_loaded')
                    cache.delete('tts_model_device')
                    
                except Exception as e:
                    logger.error(f"Error unloading TTS model: {e}", exc_info=True)
    
    def get_status(self) -> dict:
        """
        Get current status of the TTS model manager.
        
        Returns:
            dict: Status information
        """
        return {
            'loaded': self._model_loaded,
            'device': self._device,
            'initialization_failed': self._initialization_failed,
            'model_instance': self._model is not None,
        }


# Global singleton instance
tts_manager = TTSModelManager()


def get_tts_manager() -> TTSModelManager:
    """
    Get the global TTS model manager instance.
    
    Returns:
        TTSModelManager: Global instance
    """
    return tts_manager
