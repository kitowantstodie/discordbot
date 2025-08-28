"""
TikTok uploader implementation
"""

import logging
import aiohttp
import aiofiles
from typing import Dict, Any

logger = logging.getLogger(__name__)

class TikTokUploader:
    """Handles TikTok video uploads via TikTok API for Business"""
    
    def __init__(self, oauth_manager):
        self.oauth_manager = oauth_manager
        self.current_user_id = None
    
    async def is_authenticated(self) -> bool:
        """Check if user is authenticated with TikTok"""
        try:
            if not self.current_user_id:
                return False
            
            tokens = await self.oauth_manager.get_tokens(self.current_user_id, 'tiktok')
            if not tokens or 'access_token' not in tokens:
                return False
            
            # Test the token by making a simple API call
            return await self._test_token(tokens['access_token'])
            
        except Exception as e:
            logger.error(f"Error checking TikTok authentication: {e}")
            return False
    
    async def _test_token(self, access_token: str) -> bool:
        """Test if TikTok access token is valid"""
        try:
            url = "https://open-api.tiktok.com/oauth/userinfo/"
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json'
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers) as response:
                    return response.status == 200
                    
        except Exception as e:
            logger.error(f"TikTok token test error: {e}")
            return False
    
    async def upload(self, file_path: str, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Upload video to TikTok"""
        try:
            # TikTok only supports video uploads
            if file_info['type'] != 'video':
                return {
                    'success': False,
                    'error': 'TikTok only supports video uploads'
                }
            
            tokens = await self.oauth_manager.get_tokens(self.current_user_id, 'tiktok')
            if not tokens:
                raise ValueError("No TikTok authentication tokens found")
            
            access_token = tokens['access_token']
            
            # Step 1: Upload video file
            upload_result = await self._upload_video_file(access_token, file_path, file_info)
            if not upload_result['success']:
                return upload_result
            
            # Step 2: Create post with uploaded video
            post_result = await self._create_post(access_token, upload_result['upload_id'], file_info)
            return post_result
            
        except Exception as e:
            logger.error(f"TikTok upload error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _upload_video_file(self, access_token: str, file_path: str, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Upload video file to TikTok"""
        try:
            # Step 1: Initialize upload
            init_url = "https://open-api.tiktok.com/share/video/upload/"
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json'
            }
            
            # Get file size
            import os
            file_size = os.path.getsize(file_path)
            
            init_data = {
                'chunk_size': file_size,
                'total_size': file_size
            }
            
            async with aiohttp.ClientSession() as session:
                # Initialize upload
                async with session.post(init_url, headers=headers, json=init_data) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        logger.error(f"TikTok upload init failed: {response.status} - {error_text}")
                        return {'success': False, 'error': f'Upload initialization failed: {response.status}'}
                    
                    init_result = await response.json()
                    
                    if init_result.get('error_code') != 0:
                        return {
                            'success': False,
                            'error': f"TikTok API error: {init_result.get('message', 'Unknown error')}"
                        }
                    
                    upload_url = init_result['data']['upload_url']
                    upload_id = init_result['data']['upload_id']
                
                # Upload file
                async with aiofiles.open(file_path, 'rb') as file:
                    file_data = await file.read()
                
                upload_headers = {
                    'Content-Type': 'video/mp4',
                    'Content-Range': f'bytes 0-{file_size-1}/{file_size}'
                }
                
                async with session.put(upload_url, headers=upload_headers, data=file_data) as response:
                    if response.status not in [200, 201]:
                        error_text = await response.text()
                        logger.error(f"TikTok file upload failed: {response.status} - {error_text}")
                        return {'success': False, 'error': f'File upload failed: {response.status}'}
                    
                    return {
                        'success': True,
                        'upload_id': upload_id
                    }
                    
        except Exception as e:
            logger.error(f"TikTok file upload error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _create_post(self, access_token: str, upload_id: str, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Create TikTok post with uploaded video"""
        try:
            url = "https://open-api.tiktok.com/share/video/upload/"
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json'
            }
            
            post_data = {
                'video_id': upload_id,
                'text': f"Uploaded via Discord Bot - {file_info['filename']}",
                'privacy_level': 'SELF_ONLY',  # Start as private
                'disable_duet': False,
                'disable_comment': False,
                'disable_stitch': False
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=post_data) as response:
                    if response.status == 200:
                        result = await response.json()
                        
                        if result.get('error_code') == 0:
                            share_id = result['data']['share_id']
                            # TikTok URLs are typically like: https://www.tiktok.com/@username/video/{share_id}
                            # We don't have username here, so we'll provide a generic success message
                            
                            logger.info(f"Successfully uploaded video to TikTok: {share_id}")
                            
                            return {
                                'success': True,
                                'share_id': share_id,
                                'platform': 'tiktok',
                                'message': 'Video uploaded successfully to TikTok'
                            }
                        else:
                            return {
                                'success': False,
                                'error': f"TikTok API error: {result.get('message', 'Unknown error')}"
                            }
                    else:
                        error_text = await response.text()
                        logger.error(f"TikTok post creation failed: {response.status} - {error_text}")
                        return {'success': False, 'error': f'Post creation failed: {response.status}'}
                        
        except Exception as e:
            logger.error(f"TikTok post creation error: {e}")
            return {'success': False, 'error': str(e)}
    
    def set_user(self, user_id: str):
        """Set current user for authentication context"""
        self.current_user_id = user_id
