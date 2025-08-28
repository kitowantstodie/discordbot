"""
Instagram uploader implementation
"""

import logging
import aiohttp
from typing import Dict, Any

logger = logging.getLogger(__name__)

class InstagramUploader:
    """Handles Instagram media uploads via Instagram Basic Display API"""
    
    def __init__(self, oauth_manager):
        self.oauth_manager = oauth_manager
        self.current_user_id = None
    
    async def is_authenticated(self) -> bool:
        """Check if user is authenticated with Instagram"""
        try:
            if not self.current_user_id:
                return False
            
            tokens = await self.oauth_manager.get_tokens(self.current_user_id, 'instagram')
            if not tokens or 'access_token' not in tokens:
                return False
            
            # Test the token by making a simple API call
            return await self._test_token(tokens['access_token'])
            
        except Exception as e:
            logger.error(f"Error checking Instagram authentication: {e}")
            return False
    
    async def _test_token(self, access_token: str) -> bool:
        """Test if Instagram access token is valid"""
        try:
            url = f"https://graph.instagram.com/me?fields=id,username&access_token={access_token}"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    return response.status == 200
                    
        except Exception as e:
            logger.error(f"Instagram token test error: {e}")
            return False
    
    async def upload(self, file_path: str, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Upload media to Instagram"""
        try:
            tokens = await self.oauth_manager.get_tokens(self.current_user_id, 'instagram')
            if not tokens:
                raise ValueError("No Instagram authentication tokens found")
            
            access_token = tokens['access_token']
            
            # Get user Instagram account
            user_info = await self._get_user_info(access_token)
            if not user_info:
                raise ValueError("Failed to get Instagram user information")
            
            # Instagram requires different approaches for images vs videos
            if file_info['type'] == 'image':
                return await self._upload_image(access_token, file_path, file_info)
            else:
                return await self._upload_video(access_token, file_path, file_info)
                
        except Exception as e:
            logger.error(f"Instagram upload error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _get_user_info(self, access_token: str) -> Dict[str, Any]:
        """Get Instagram user information"""
        try:
            url = f"https://graph.instagram.com/me?fields=id,username&access_token={access_token}"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        logger.error(f"Failed to get Instagram user info: {response.status}")
                        return None
                        
        except Exception as e:
            logger.error(f"Instagram user info error: {e}")
            return None
    
    async def _upload_image(self, access_token: str, file_path: str, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Upload image to Instagram"""
        try:
            # Note: Instagram Basic Display API is read-only
            # For posting, you need Instagram Graph API with business accounts
            # This is a simplified implementation
            
            return {
                'success': False,
                'error': 'Instagram image uploads require Instagram Graph API with business account (not implemented in Basic Display API)'
            }
            
        except Exception as e:
            logger.error(f"Instagram image upload error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _upload_video(self, access_token: str, file_path: str, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Upload video to Instagram"""
        try:
            # Note: Instagram Basic Display API is read-only
            # For posting, you need Instagram Graph API with business accounts
            
            return {
                'success': False,
                'error': 'Instagram video uploads require Instagram Graph API with business account (not implemented in Basic Display API)'
            }
            
        except Exception as e:
            logger.error(f"Instagram video upload error: {e}")
            return {'success': False, 'error': str(e)}
    
    def set_user(self, user_id: str):
        """Set current user for authentication context"""
        self.current_user_id = user_id
