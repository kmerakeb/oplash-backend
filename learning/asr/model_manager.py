# learning/asr/model_manager.py
"""
ASR Model Manager with Lazy Loading for Multiple Dialects
==========================================================
Manages Wav2Vec2 models for speech recognition.
"""
import os
import torch
import logging
from threading import Lock
from typing import Optional, Dict, Tuple
from django.conf import settings
from django.core.cache import cache
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor

logger = logging.getLogger(__name__)


class ASRModelManager:
    """
    Singleton manager for ASR models with lazy loading.
    Supports multiple dialects (Kabyle, Tifinagh, etc.).
    
    Features:
    - Lazy loading per dialect
    - Thread-safe operations
    - Graceful error handling
    - Model status caching
    - GPU acceleration when available
    """
    
    _instance: Optional['ASRModelManager'] = None
    _lock = Lock()
    _models: Dict[str, Wav2Vec2ForCTC] = {}
    _processors: Dict[str, Wav2Vec2Processor] = {}
    _device: Optional[str] = None
    
    # Supported dialects and their model directories
    SUPPORTED_DIALECTS = {
        'kabyle': 'asr_kabyle_final',
        'tifinagh': 'asr_tifinagh_final',
    }
    
    def __new__(cls):
        """Ensure only one instance exists (Singleton pattern)."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize device selection on first instantiation."""
        if self._device is None:
            self._initialize_device()
    
    def _initialize_device(self):
        """Determine the best device for inference."""
        try:
            if torch.cuda.is_available():
                self._device = "cuda"
                gpu_name = torch.cuda.get_device_name(0)
                logger.info(f"ASR: Using CUDA GPU ({gpu_name})")
            elif hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
                self._device = "mps"
                logger.info("ASR: Using Apple MPS")
            else:
                self._device = "cpu"
                logger.warning("ASR: Using CPU (inference will be slower)")
        except Exception as e:
            logger.error(f"Device initialization failed: {e}")
            self._device = "cpu"
    
    def _validate_dialect(self, dialect: str) -> bool:
        """
        Validate that dialect is supported.
        
        Args:
            dialect: Dialect name to validate
            
        Returns:
            bool: True if dialect is supported
        """
        if dialect not in self.SUPPORTED_DIALECTS:
            logger.error(
                f"Unsupported dialect: {dialect}. "
                f"Supported: {', '.join(self.SUPPORTED_DIALECTS.keys())}"
            )
            return False
        return True
    
    def _get_model_directory(self, dialect: str) -> str:
        """
        Get the model directory path for a dialect.
        
        Args:
            dialect: Dialect name
            
        Returns:
            str: Path to model directory
        """
        model_dir_name = self.SUPPORTED_DIALECTS[dialect]
        return os.path.join(
            settings.BASE_DIR,
            "learning",
            "asr",
            model_dir_name
        )
    
    def load_model(self, dialect: str, force_reload: bool = False) -> bool:
        """
        Load ASR model for specific dialect.
        
        Args:
            dialect: Dialect to load ('kabyle', 'tifinagh', etc.)
            force_reload: Force reload even if already loaded
            
        Returns:
            bool: True if model loaded successfully
        """
        # Validate dialect
        if not self._validate_dialect(dialect):
            return False
        
        # Return early if already loaded and not forcing reload
        if dialect in self._models and not force_reload:
            logger.debug(f"ASR model for '{dialect}' already loaded")
            return True
        
        # Check if loading previously failed (cached in Redis)
        cache_key = f'asr_model_{dialect}_failed'
        if cache.get(cache_key) and not force_reload:
            logger.warning(
                f"ASR model for '{dialect}' previously failed to load. "
                "Skipping retry."
            )
            return False
        
        with self._lock:
            try:
                model_dir = self._get_model_directory(dialect)
                
                # Check if model directory exists
                if not os.path.isdir(model_dir):
                    logger.error(
                        f"ASR model directory not found for '{dialect}': {model_dir}"
                    )
                    cache.set(cache_key, True, timeout=300)  # Cache failure for 5 min
                    return False
                
                # Check for required files
                required_files = ['config.json', 'preprocessor_config.json']
                missing_files = [
                    f for f in required_files 
                    if not os.path.exists(os.path.join(model_dir, f))
                ]
                
                if missing_files:
                    logger.error(
                        f"Missing required files for '{dialect}': {missing_files}"
                    )
                    cache.set(cache_key, True, timeout=300)
                    return False
                
                logger.info(f"Loading ASR model for '{dialect}'...")
                
                # Load processor and model
                processor = Wav2Vec2Processor.from_pretrained(model_dir)
                model = Wav2Vec2ForCTC.from_pretrained(model_dir)
                
                # Set to eval mode
                model.eval()
                
                # Move to appropriate device
                if self._device == 'cuda':
                    model = model.cuda()
                elif self._device == 'mps':
                    model = model.to('mps')
                
                # Store in manager
                self._processors[dialect] = processor
                self._models[dialect] = model
                
                logger.info(
                    f"ASR model for '{dialect}' loaded successfully on {self._device}"
                )
                
                # Cache success
                cache.set(f'asr_model_{dialect}_loaded', True, timeout=None)
                cache.delete(cache_key)  # Clear failure cache
                
                return True
                
            except Exception as e:
                logger.error(
                    f"Failed to load ASR model for '{dialect}': {e}",
                    exc_info=True
                )
                
                # Cache failure
                cache.set(cache_key, True, timeout=300)
                cache.set(f'asr_model_{dialect}_loaded', False, timeout=300)
                
                return False
    
    def get_model(self, dialect: str) -> Tuple[Optional[Wav2Vec2Processor], 
                                               Optional[Wav2Vec2ForCTC]]:
        """
        Get processor and model for dialect.
        Loads automatically if not already loaded.
        
        Args:
            dialect: Dialect name
            
        Returns:
            Tuple of (processor, model) or (None, None) if loading failed
        """
        if not self._validate_dialect(dialect):
            return None, None
        
        # Load if not already loaded
        if dialect not in self._models:
            if not self.load_model(dialect):
                return None, None
        
        return self._processors.get(dialect), self._models.get(dialect)
    
    def is_ready(self, dialect: str) -> bool:
        """
        Check if model is ready for dialect.
        
        Args:
            dialect: Dialect name
            
        Returns:
            bool: True if model is loaded and ready
        """
        if not self._validate_dialect(dialect):
            return False
        
        return (dialect in self._models and 
                dialect in self._processors and
                self._models[dialect] is not None and
                self._processors[dialect] is not None)
    
    def get_device(self) -> Optional[str]:
        """
        Get the device being used for inference.
        
        Returns:
            str: Device name ('cuda', 'mps', or 'cpu')
        """
        return self._device
    
    def unload_model(self, dialect: str):
        """
        Unload model for specific dialect from memory.
        
        Args:
            dialect: Dialect to unload
        """
        if not self._validate_dialect(dialect):
            return
        
        with self._lock:
            try:
                if dialect in self._models:
                    del self._models[dialect]
                    logger.debug(f"Unloaded model for '{dialect}'")
                
                if dialect in self._processors:
                    del self._processors[dialect]
                    logger.debug(f"Unloaded processor for '{dialect}'")
                
                # Clear GPU cache if using CUDA
                if self._device == 'cuda' and torch.cuda.is_available():
                    torch.cuda.empty_cache()
                
                # Update cache
                cache.delete(f'asr_model_{dialect}_loaded')
                
                logger.info(f"ASR model for '{dialect}' unloaded from memory")
                
            except Exception as e:
                logger.error(f"Error unloading ASR model for '{dialect}': {e}")
    
    def unload_all_models(self):
        """Unload all models from memory."""
        dialects = list(self._models.keys())
        for dialect in dialects:
            self.unload_model(dialect)
    
    def get_loaded_dialects(self) -> list:
        """
        Get list of currently loaded dialects.
        
        Returns:
            list: List of loaded dialect names
        """
        return list(self._models.keys())
    
    def get_status(self) -> dict:
        """
        Get current status of all ASR models.
        
        Returns:
            dict: Status information
        """
        status = {
            'device': self._device,
            'supported_dialects': list(self.SUPPORTED_DIALECTS.keys()),
            'loaded_dialects': self.get_loaded_dialects(),
            'dialects': {}
        }
        
        for dialect in self.SUPPORTED_DIALECTS.keys():
            status['dialects'][dialect] = {
                'loaded': self.is_ready(dialect),
                'model_directory': self._get_model_directory(dialect),
                'directory_exists': os.path.isdir(self._get_model_directory(dialect))
            }
        
        return status
    
    def preload_all_models(self):
        """
        Preload all available models.
        Useful for production environments to reduce first-request latency.
        """
        logger.info("Preloading all ASR models...")
        success_count = 0
        
        for dialect in self.SUPPORTED_DIALECTS.keys():
            if self.load_model(dialect):
                success_count += 1
        
        logger.info(
            f"Preloaded {success_count}/{len(self.SUPPORTED_DIALECTS)} ASR models"
        )
        
        return success_count


# Global singleton instance
asr_manager = ASRModelManager()


def get_asr_manager() -> ASRModelManager:
    """
    Get the global ASR model manager instance.
    
    Returns:
        ASRModelManager: Global instance
    """
    return asr_manager
