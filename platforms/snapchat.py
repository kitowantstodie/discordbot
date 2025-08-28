"""
Snapchat uploader implementation
"""

import logging
import aiohttp
import aiofiles
from typing import Dict, Any

logger = logging.getLogger(__name__)

class SnapchatUploader:
    """Handles Snapchat media uploads via Snapchat Kit API"""
    
    def __init__(self, oauth_manager):
        self.oauth_manager = oauth_manager
        self.current_user_id = None
    
    async def is_authenticated(self) -> bool:
        """Check if user is authenticated with Snapchat"""
        try:
            if not self.current_user_id:
                return False
            
            tokens = await self.oauth_manager.get_tokens(self.current_user_id, 'snapchat')
            if not tokens or 'access_token' not in tokens:
                return False
            
            # Test the token by making a simple API call
            return await self._test_token(tokens['access_token'])
            
        except Exception as e:
            logger.error(f"Error checking Snapchat authentication: {e}")
            return False
    
    async def _test_token(self, access_token: str) -> bool:
        """Test if Snapchat access token is valid"""
        try:
            url = "https://adsapi.snapchat.com/v1/me"
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json'
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers) as response:
                    return response.status == 200
                    
        except Exception as e:
            logger.error(f"Snapchat token test error: {e}")
            return False
    
    async def upload(self, file_path: str, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Upload media to Snapchat"""
        try:
            tokens = await self.oauth_manager.get_tokens(self.current_user_id, 'snapchat')
            if not tokens:
                raise ValueError("No Snapchat authentication tokens found")
            
            access_token = tokens['access_token']
            
            # Snapchat supports both images and videos
            if file_info['type'] == 'image':
                return await self._upload_image(access_token, file_path, file_info)
            else:
                return await self._upload_video(access_token, file_path, file_info)
                
        except Exception as e:
            logger.error(f"Snapchat upload error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _upload_image(self, access_token: str, file_path: str, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Upload image to Snapchat"""
        try:
            # Step 1: Upload media file
            upload_result = await self._upload_media_file(access_token, file_path, file_info)
            if not upload_result['success']:
                return upload_result
            
            # Step 2: Create creative with uploaded media
            creative_result = await self._create_creative(access_token, upload_result['media_id'], file_info)
            return creative_result
            
        except Exception as e:
            logger.error(f"Snapchat image upload error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _upload_video(self, access_token: str, file_path: str, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Upload video to Snapchat"""
        try:
            # Step 1: Upload media file
            upload_result = await self._upload_media_file(access_token, file_path, file_info)
            if not upload_result['success']:
                return upload_result
            
            # Step 2: Create creative with uploaded media
            creative_result = await self._create_creative(access_token, upload_result['media_id'], file_info)
            return creative_result
            
        except Exception as e:
            logger.error(f"Snapchat video upload error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _upload_media_file(self, access_token: str, file_path: str, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Upload media file to Snapchat"""
        try:
            url = "https://adsapi.snapchat.com/v1/media"
            headers = {
                'Authorization': f'Bearer {access_token}'
            }
            
            # Determine media type
            media_type = 'VIDEO' if file_info['type'] == 'video' else 'IMAGE'
            
            async with aiofiles.open(file_path, 'rb') as file:
                file_data = await file.read()
            
            # Create multipart form data
            data = aiohttp.FormData()
            data.add_field('media', file_data, 
                          filename=file_info['filename'],
                          content_type=file_info.get('mime_type', 'application/octet-stream'))
            data.add_field('type', media_type)
            data.add_field('name', f"Discord Bot Upload - {file_info['filename']}")
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, data=data) as response:
                    if response.status == 200:
                        result = await response.json()
                        
                        if 'media' in result and len(result['media']) > 0:
                            media_id = result['media'][0]['id']
                            logger.info(f"Successfully uploaded media to Snapchat: {media_id}")
                            
                            return {
                                'success': True,
                                'media_id': media_id
                            }
                        else:
                            return {'success': False, 'error': 'No media ID returned from Snapchat'}
                    else:
                        error_text = await response.text()
                        logger.error(f"Snapchat media upload failed: {response.status} - {error_text}")
                        return {'success': False, 'error': f'Media upload failed: {response.status}'}
                        
        except Exception as e:
            logger.error(f"Snapchat media upload error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _create_creative(self, access_token: str, media_id: str, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Create Snapchat creative with uploaded media"""
        try:
            url = "https://adsapi.snapchat.com/v1/creatives"
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json'
            }
            
            creative_data = {
                'creatives': [{
                    'name': f"Discord Bot Creative - {file_info['filename']}",
                    'type': 'SNAP_AD',
                    'packaging_status': 'PENDING',
                    'review_status': 'PENDING_REVIEW',
                    'shareable': True,
                    'ad_product': 'SNAP_ADS',
                    'top_snap_media_id': media_id,
                    'headline': f"Uploaded via Discord Bot",
                    'brand_name': "Discord Bot"
                }]
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=creative_data) as response:
                    if response.status == 200:
                        result = await response.json()
                        
                        if 'creatives' in result and len(result['creatives']) > 0:
                            creative = result['creatives'][0]
                            creative_id = creative['id']
                            
                            logger.info(f"Successfully created Snapchat creative: {creative_id}")
                            
                            return {
                                'success': True,
                                'creative_id': creative_id,
                                'media_id': media_id,
                                'platform': 'snapchat',
                                'message': 'Media uploaded successfully to Snapchat'
                            }
                        else:
                            return {'success': False, 'error': 'No creative returned from Snapchat'}
                    else:
                        error_text = await response.text()
                        logger.error(f"Snapchat creative creation failed: {response.status} - {error_text}")
                        return {'success': False, 'error': f'Creative creation failed: {response.status}'}
                        
        except Exception as e:
            logger.error(f"Snapchat creative creation error: {e}")
            return {'success': False, 'error': str(e)}
    
    def set_user(self, user_id: str):
        """Set current user for authentication context"""
        self.current_user_id = user_id
