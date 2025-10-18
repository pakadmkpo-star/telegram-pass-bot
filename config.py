import os
import logging
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    """Configuration management for the Telegram pass automation bot."""
    
    def __init__(self):
        # Validate required environment variables
        self._validate_config()
        
        # Telegram account credentials
        self.api_id = int(os.getenv('API_ID'))
        self.api_hash = os.getenv('API_HASH')
        self.phone = os.getenv('PHONE')
        
        # Chat configuration
        self.monitor_chat_id = int(os.getenv('MONITOR_CHAT_ID'))
        self.pass_bot_username = os.getenv('PASS_BOT_USERNAME', 'ukfgvisitors_bot')
        
        # Logging configuration
        self.log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
        
        # Session file name
        self.session = 'bot_session'
    
    def _validate_config(self):
        """Validate that all required environment variables are set."""
        required_vars = [
            'API_ID', 'API_HASH', 'PHONE',
            'MONITOR_CHAT_ID'
        ]
        
        missing_vars = []
        for var in required_vars:
            if not os.getenv(var):
                missing_vars.append(var)
        
        if missing_vars:
            raise ValueError(f"Missing required environment variables: {', '.join(missing_vars)}")
    
    def setup_logging(self):
        """Setup logging configuration."""
        logging.basicConfig(
            level=getattr(logging, self.log_level),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.StreamHandler(),
                logging.FileHandler('bot.log')
            ]
        )
        
        # Reduce Telethon logging verbosity
        logging.getLogger('telethon').setLevel(logging.WARNING)
        
        return logging.getLogger(__name__)
