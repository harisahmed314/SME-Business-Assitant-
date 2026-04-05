"""
Configuration Settings - IMPROVED VERSION
Optimized for GPT-4o-mini + Whisper
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Settings:
    """Enhanced Configuration Settings"""
    
    # Directories
    BASE_DIR = Path(__file__).parent
    DATA_DIR = BASE_DIR / "data"
    LOGS_DIR = BASE_DIR / "logs"
    
    # ========== OPENAI SETTINGS ==========
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    
    # Model Selection (IMPROVED)
    # Options:
    # - gpt-4o-mini (RECOMMENDED: Best balance - fast, cheap, quality)
    # - gpt-4-turbo (High quality, expensive)
    # - gpt-3.5-turbo (Fastest, cheapest, good enough)
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    
    # Model Parameters (Optimized for SHORT responses)
    MODEL_TEMPERATURE = float(os.getenv("MODEL_TEMPERATURE", "0.7"))
    MODEL_MAX_TOKENS = int(os.getenv("MODEL_MAX_TOKENS", "300"))  # Short responses
    
    # ========== VOICE SETTINGS ==========
    # Use Whisper API for better accuracy
    USE_WHISPER = os.getenv("USE_WHISPER", "true").lower() == "true"
    
    # Language Settings
    SPEECH_LANGUAGE = os.getenv("SPEECH_LANGUAGE", "ur-PK")  # Urdu/Roman Urdu
    SPEECH_TIMEOUT = int(os.getenv("SPEECH_TIMEOUT", "10"))
    SPEECH_PHRASE_LIMIT = int(os.getenv("SPEECH_PHRASE_LIMIT", "15"))
    
    # ========== BUSINESS THRESHOLDS ==========
    OLD_STOCK_DAYS = int(os.getenv("OLD_STOCK_DAYS", "90"))
    LOW_STOCK_THRESHOLD = int(os.getenv("LOW_STOCK_THRESHOLD", "5"))
    PROFIT_MARGIN_TARGET = float(os.getenv("PROFIT_MARGIN_TARGET", "0.20"))  # 20%
    
    # ========== DATA FILES ==========
    SNR_FILE = os.getenv("SNR_FILE", "data/SNR_1-27-26.xlsx")
    SALES_FILE = os.getenv("SALES_FILE", "data/Sales_Report.xlsx")
    
    # ========== CONVERSATION SETTINGS ==========
    MAX_CONVERSATION_HISTORY = int(os.getenv("MAX_CONVERSATION_HISTORY", "10"))
    THREAD_STORAGE_FILE = "data/threads.json"
    
    # ========== RATE LIMITING ==========
    MAX_REQUESTS_PER_MINUTE = int(os.getenv("MAX_REQUESTS_PER_MINUTE", "20"))
    MAX_TOKENS_PER_DAY = int(os.getenv("MAX_TOKENS_PER_DAY", "100000"))
    
    # ========== CACHING ==========
    CACHE_TIMEOUT_MINUTES = int(os.getenv("CACHE_TIMEOUT_MINUTES", "5"))
    ENABLE_CACHING = os.getenv("ENABLE_CACHING", "true").lower() == "true"
    
    def __init__(self):
        """Initialize and create directories"""
        self.DATA_DIR.mkdir(exist_ok=True)
        self.LOGS_DIR.mkdir(exist_ok=True)
    
    def validate(self) -> bool:
        """
        Validate configuration
        Returns True if valid, raises ValueError if not
        """
        # Check API key
        if not self.OPENAI_API_KEY:
            raise ValueError(
                "❌ OPENAI_API_KEY not found!\n"
                "\n"
                "Solution:\n"
                "1. Create a .env file in project root\n"
                "2. Add this line: OPENAI_API_KEY=sk-your-key-here\n"
                "3. Get key from: https://platform.openai.com/api-keys"
            )
        
        # Check if API key format is valid
        if not self.OPENAI_API_KEY.startswith(('sk-', 'sk-proj-')):
            raise ValueError(
                "❌ Invalid API key format!\n"
                "OpenAI keys start with 'sk-' or 'sk-proj-'"
            )
        
        # Warn about missing data files
        if not Path(self.SNR_FILE).exists():
            print(f"⚠️  Warning: SNR file not found: {self.SNR_FILE}")
            print(f"   → Place your inventory Excel file here")
        
        if not Path(self.SALES_FILE).exists():
            print(f"⚠️  Warning: Sales file not found: {self.SALES_FILE}")
            print(f"   → Place your sales Excel file here")
        
        # Show configuration
        print("\n✅ Configuration validated!")
        print(f"   Model: {self.OPENAI_MODEL}")
        print(f"   Whisper: {'Enabled' if self.USE_WHISPER else 'Disabled'}")
        print(f"   Max Tokens: {self.MODEL_MAX_TOKENS}")
        print(f"   Rate Limit: {self.MAX_REQUESTS_PER_MINUTE}/min\n")
        
        return True
    
    def get_summary(self) -> dict:
        """Get configuration summary"""
        return {
            "model": self.OPENAI_MODEL,
            "max_tokens": self.MODEL_MAX_TOKENS,
            "temperature": self.MODEL_TEMPERATURE,
            "whisper_enabled": self.USE_WHISPER,
            "language": self.SPEECH_LANGUAGE,
            "rate_limit": self.MAX_REQUESTS_PER_MINUTE,
            "caching": self.ENABLE_CACHING
        }


# Global settings instance
settings = Settings()


# ========== EXAMPLE .env FILE ==========
"""
Create a file named '.env' in your project root with:

# Required
OPENAI_API_KEY=sk-proj-your-key-here

# Optional (with defaults)
OPENAI_MODEL=gpt-4o-mini
MODEL_TEMPERATURE=0.7
MODEL_MAX_TOKENS=300

# Voice
USE_WHISPER=true
SPEECH_LANGUAGE=ur-PK

# Business
OLD_STOCK_DAYS=90
PROFIT_MARGIN_TARGET=0.20

# Files
SNR_FILE=data/SNR_1-27-26.xlsx
SALES_FILE=data/Sales_Report.xlsx

# Rate Limiting
MAX_REQUESTS_PER_MINUTE=20
"""