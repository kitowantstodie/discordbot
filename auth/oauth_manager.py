"""
OAuth authentication manager for social media platforms
"""

import logging
import secrets
import urllib.parse
from typing import Optional, Dict, Any
from storage.token_storage import TokenStorage
from utils.config import Config

logger = logging.getLogger(__name__)

class OAuthManager:
    """Manages OAuth authentication for all platforms"""
    
    def __init__(self):
        self.config = Config()
        self.token_storage = TokenStorage()
        self.pending_auths = {}  # Store state tokens for pending authentications
    
    async def get_auth_url(self, platform: str, user_id: str) -> str:
        """Generate OAuth URL for platform authentication"""
        try:
            # Generate random state for security
            state = secrets.token_urlsafe(32)
            self.pending_auths[state] = {
                'platform': platform,
                'user_id': user_id
            }
            
            if platform == 'youtube':
                return self._get_youtube_auth_url(state)
            elif platform == 'instagram':
                return self._get_instagram_auth_url(state)
            elif platform == 'tiktok':
                return self._get_tiktok_auth_url(state)
            elif platform == 'snapchat':
                return self._get_snapchat_auth_url(state)
            else:
                raise ValueError(f"Unsupported platform: {platform}")
                
        except Exception as e:
            logger.error(f"Error generating auth URL for {platform}: {e}")
            raise
    
    def _get_youtube_auth_url(self, state: str) -> str:
        """Generate YouTube OAuth URL"""
        base_url = "https://accounts.google.com/o/oauth2/v2/auth"
        params = {
            'client_id': self.config.youtube_client_id,
            'redirect_uri': f"{self.config.base_url}/auth/youtube/callback",
            'scope': 'https://www.googleapis.com/auth/youtube.upload',
            'response_type': 'code',
            'access_type': 'offline',
            'prompt': 'consent',
            'state': state
        }
        return f"{base_url}?{urllib.parse.urlencode(params)}"
    
    def _get_instagram_auth_url(self, state: str) -> str:
        """Generate Instagram OAuth URL"""
        base_url = "https://api.instagram.com/oauth/authorize"
        params = {
            'client_id': self.config.instagram_client_id,
            'redirect_uri': f"{self.config.base_url}/auth/instagram/callback",
            'scope': 'user_profile,user_media',
            'response_type': 'code',
            'state': state
        }
        return f"{base_url}?{urllib.parse.urlencode(params)}"
    
    def _get_tiktok_auth_url(self, state: str) -> str:
        """Generate TikTok OAuth URL"""
        base_url = "https://www.tiktok.com/auth/authorize/"
        params = {
            'client_key': self.config.tiktok_client_key,
            'redirect_uri': f"{self.config.base_url}/auth/tiktok/callback",
            'scope': 'video.upload',
            'response_type': 'code',
            'state': state
        }
        return f"{base_url}?{urllib.parse.urlencode(params)}"
    
    def _get_snapchat_auth_url(self, state: str) -> str:
        """Generate Snapchat OAuth URL"""
        base_url = "https://accounts.snapchat.com/login/oauth2/authorize"
        params = {
            'client_id': self.config.snapchat_client_id,
            'redirect_uri': f"{self.config.base_url}/auth/snapchat/callback",
            'scope': 'snapchat-marketing-api',
            'response_type': 'code',
            'state': state
        }
        return f"{base_url}?{urllib.parse.urlencode(params)}"
    
    async def handle_callback(self, platform: str, code: str, state: str) -> bool:
        """Handle OAuth callback and exchange code for tokens"""
        try:
            # Validate state
            if state not in self.pending_auths:
                logger.error(f"Invalid state token: {state}")
                return False
            
            auth_info = self.pending_auths.pop(state)
            user_id = auth_info['user_id']
            
            # Exchange code for tokens
            tokens = await self._exchange_code_for_tokens(platform, code)
            
            if tokens:
                # Store tokens
                await self.token_storage.store_tokens(user_id, platform, tokens)
                logger.info(f"Successfully authenticated {platform} for user {user_id}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error handling {platform} callback: {e}")
            return False
    
    async def _exchange_code_for_tokens(self, platform: str, code: str) -> Optional[Dict[str, Any]]:
        """Exchange authorization code for access tokens"""
        import aiohttp
        
        try:
            if platform == 'youtube':
                return await self._exchange_youtube_code(code)
            elif platform == 'instagram':
                return await self._exchange_instagram_code(code)
            elif platform == 'tiktok':
                return await self._exchange_tiktok_code(code)
            elif platform == 'snapchat':
                return await self._exchange_snapchat_code(code)
            else:
                raise ValueError(f"Unsupported platform: {platform}")
                
        except Exception as e:
            logger.error(f"Error exchanging code for {platform}: {e}")
            return None
    
    async def _exchange_youtube_code(self, code: str) -> Optional[Dict[str, Any]]:
        """Exchange YouTube authorization code for tokens"""
        import aiohttp
        
        url = "https://oauth2.googleapis.com/token"
        data = {
            'client_id': self.config.youtube_client_id,
            'client_secret': self.config.youtube_client_secret,
            'code': code,
            'grant_type': 'authorization_code',
            'redirect_uri': f"{self.config.base_url}/auth/youtube/callback"
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=data) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logger.error(f"YouTube token exchange failed: {response.status}")
                    return None
    
    async def _exchange_instagram_code(self, code: str) -> Optional[Dict[str, Any]]:
        """Exchange Instagram authorization code for tokens"""
        import aiohttp
        
        url = "https://api.instagram.com/oauth/access_token"
        data = {
            'client_id': self.config.instagram_client_id,
            'client_secret': self.config.instagram_client_secret,
            'grant_type': 'authorization_code',
            'redirect_uri': f"{self.config.base_url}/auth/instagram/callback",
            'code': code
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=data) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logger.error(f"Instagram token exchange failed: {response.status}")
                    return None
    
    async def _exchange_tiktok_code(self, code: str) -> Optional[Dict[str, Any]]:
        """Exchange TikTok authorization code for tokens"""
        import aiohttp
        
        url = "https://open-api.tiktok.com/oauth/access_token/"
        data = {
            'client_key': self.config.tiktok_client_key,
            'client_secret': self.config.tiktok_client_secret,
            'code': code,
            'grant_type': 'authorization_code',
            'redirect_uri': f"{self.config.base_url}/auth/tiktok/callback"
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=data) as response:
                if response.status == 200:
                    result = await response.json()
                    return result.get('data')
                else:
                    logger.error(f"TikTok token exchange failed: {response.status}")
                    return None
    
    async def _exchange_snapchat_code(self, code: str) -> Optional[Dict[str, Any]]:
        """Exchange Snapchat authorization code for tokens"""
        import aiohttp
        
        url = "https://accounts.snapchat.com/login/oauth2/access_token"
        data = {
            'client_id': self.config.snapchat_client_id,
            'client_secret': self.config.snapchat_client_secret,
            'code': code,
            'grant_type': 'authorization_code',
            'redirect_uri': f"{self.config.base_url}/auth/snapchat/callback"
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=data) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logger.error(f"Snapchat token exchange failed: {response.status}")
                    return None
    
    async def get_tokens(self, user_id: str, platform: str) -> Optional[Dict[str, Any]]:
        """Get stored tokens for user and platform"""
        return await self.token_storage.get_tokens(user_id, platform)
    
    async def refresh_tokens(self, user_id: str, platform: str) -> Optional[Dict[str, Any]]:
        """Refresh expired tokens"""
        try:
            tokens = await self.get_tokens(user_id, platform)
            if not tokens or 'refresh_token' not in tokens:
                return None
            
            if platform == 'youtube':
                return await self._refresh_youtube_tokens(user_id, tokens)
            # Other platforms may not support refresh tokens
            
        except Exception as e:
            logger.error(f"Error refreshing tokens for {platform}: {e}")
            return None
    
    async def _refresh_youtube_tokens(self, user_id: str, tokens: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Refresh YouTube access tokens"""
        import aiohttp
        
        url = "https://oauth2.googleapis.com/token"
        data = {
            'client_id': self.config.youtube_client_id,
            'client_secret': self.config.youtube_client_secret,
            'refresh_token': tokens['refresh_token'],
            'grant_type': 'refresh_token'
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=data) as response:
                if response.status == 200:
                    new_tokens = await response.json()
                    # Keep the refresh token if not provided in response
                    if 'refresh_token' not in new_tokens:
                        new_tokens['refresh_token'] = tokens['refresh_token']
                    
                    # Store updated tokens
                    await self.token_storage.store_tokens(user_id, 'youtube', new_tokens)
                    return new_tokens
                else:
                    logger.error(f"YouTube token refresh failed: {response.status}")
                    return None
