"""
Configuration management for the Discord bot
"""

import os
from typing import Optional

class Config:
    """Configuration class for managing environment variables and settings"""
    
    def __init__(self):
        # Discord Bot Configuration
        self.discord_bot_token = os.getenv('DISCORD_BOT_TOKEN')
        
        # Base URL for OAuth callbacks
        self.base_url = os.getenv('BASE_URL', 'http://localhost:5000')
        
        # YouTube API Configuration
        self.youtube_client_id = os.getenv('YOUTUBE_CLIENT_ID')
        self.youtube_client_secret = os.getenv('YOUTUBE_CLIENT_SECRET')
        
        # Instagram API Configuration
        self.instagram_client_id = os.getenv('INSTAGRAM_CLIENT_ID')
        self.instagram_client_secret = os.getenv('INSTAGRAM_CLIENT_SECRET')
        
        # TikTok API Configuration
        self.tiktok_client_key = os.getenv('TIKTOK_CLIENT_KEY')
        self.tiktok_client_secret = os.getenv('TIKTOK_CLIENT_SECRET')
        
        # Snapchat API Configuration
        self.snapchat_client_id = os.getenv('SNAPCHAT_CLIENT_ID')
        self.snapchat_client_secret = os.getenv('SNAPCHAT_CLIENT_SECRET')
        
        # Database/Storage Configuration
        self.token_storage_path = os.getenv('TOKEN_STORAGE_PATH', './data/tokens.json')
        
        # Web Server Configuration
        self.web_host = os.getenv('WEB_HOST', '0.0.0.0')
        self.web_port = int(os.getenv('WEB_PORT', '5000'))
        
        # Validation
        self._validate_config()
    
    def _validate_config(self):
        """Validate required configuration values"""
        required_vars = {
            'DISCORD_BOT_TOKEN': self.discord_bot_token,
        }
        
        missing_vars = [var for var, value in required_vars.items() if not value]
        
        if missing_vars:
            raise ValueError(f"Missing required environment variables: {', '.join(missing_vars)}")
        
        # Warn about missing platform credentials
        platform_configs = {
            'YouTube': (self.youtube_client_id, self.youtube_client_secret),
            'Instagram': (self.instagram_client_id, self.instagram_client_secret),
            'TikTok': (self.tiktok_client_key, self.tiktok_client_secret),
            'Snapchat': (self.snapchat_client_id, self.snapchat_client_secret)
        }
        
        for platform, (client_id, client_secret) in platform_configs.items():
            if not client_id or not client_secret:
                print(f"Warning: {platform} API credentials not configured - uploads to {platform} will be disabled")
    
    @property
    def has_youtube_config(self) -> bool:
        """Check if YouTube configuration is complete"""
        return bool(self.youtube_client_id and self.youtube_client_secret)
    
    @property
    def has_instagram_config(self) -> bool:
        """Check if Instagram configuration is complete"""
        return bool(self.instagram_client_id and self.instagram_client_secret)
    
    @property
    def has_tiktok_config(self) -> bool:
        """Check if TikTok configuration is complete"""
        return bool(self.tiktok_client_key and self.tiktok_client_secret)
    
    @property
    def has_snapchat_config(self) -> bool:
        """Check if Snapchat configuration is complete"""
        return bool(self.snapchat_client_id and self.snapchat_client_secret)
    
    def get_platform_configs(self) -> dict:
        """Get available platform configurations"""
        return {
            'youtube': self.has_youtube_config,
            'instagram': self.has_instagram_config,
            'tiktok': self.has_tiktok_config,
            'snapchat': self.has_snapchat_config
        }
