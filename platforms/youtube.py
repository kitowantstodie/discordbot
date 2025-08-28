"""
YouTube uploader implementation
"""

import logging
import asyncio
from typing import Dict, Any, Optional
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

logger = logging.getLogger(__name__)

class YouTubeUploader:
    """Handles YouTube video uploads via YouTube Data API v3"""
    
    def __init__(self, oauth_manager):
        self.oauth_manager = oauth_manager
        self.current_user_id = None
        self.service = None
    
    async def is_authenticated(self) -> bool:
        """Check if user is authenticated with YouTube"""
        try:
            if not self.current_user_id:
                return False
            
            tokens = await self.oauth_manager.get_tokens(self.current_user_id, 'youtube')
            if not tokens:
                return False
            
            # Try to build service to verify tokens
            credentials = self._build_credentials(tokens)
            if credentials and not credentials.expired:
                return True
            
            # Try to refresh if expired
            if credentials and credentials.expired and credentials.refresh_token:
                try:
                    credentials.refresh(Request())
                    # Update stored tokens
                    token_data = {
                        'access_token': credentials.token,
                        'refresh_token': credentials.refresh_token,
                        'token_type': 'Bearer',
                        'expires_in': 3600
                    }
                    await self.oauth_manager.token_storage.store_tokens(
                        self.current_user_id, 'youtube', token_data
                    )
                    return True
                except Exception as e:
                    logger.error(f"Failed to refresh YouTube tokens: {e}")
                    return False
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking YouTube authentication: {e}")
            return False
    
    def _build_credentials(self, tokens: Dict[str, Any]) -> Optional[Credentials]:
        """Build Google OAuth2 credentials from tokens"""
        try:
            return Credentials(
                token=tokens.get('access_token'),
                refresh_token=tokens.get('refresh_token'),
                token_uri='https://oauth2.googleapis.com/token',
                client_id=self.oauth_manager.config.youtube_client_id,
                client_secret=self.oauth_manager.config.youtube_client_secret
            )
        except Exception as e:
            logger.error(f"Error building YouTube credentials: {e}")
            return None
    
    async def upload(self, file_path: str, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Upload video or image to YouTube"""
        try:
            # Get authentication tokens
            tokens = await self.oauth_manager.get_tokens(self.current_user_id, 'youtube')
            if not tokens:
                raise ValueError("No YouTube authentication tokens found")
            
            credentials = self._build_credentials(tokens)
            if not credentials:
                raise ValueError("Failed to build YouTube credentials")
            
            # Build YouTube service
            youtube = build('youtube', 'v3', credentials=credentials)
            
            # Determine upload type based on file
            if file_info['type'] == 'video':
                return await self._upload_video(youtube, file_path, file_info)
            else:
                # For images, we'll upload as a video with a static image
                return await self._upload_image_as_video(youtube, file_path, file_info)
                
        except Exception as e:
            logger.error(f"YouTube upload error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _upload_video(self, youtube, file_path: str, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Upload video to YouTube"""
        try:
            # Video metadata
            body = {
                'snippet': {
                    'title': f"Uploaded via Discord Bot - {file_info['filename']}",
                    'description': 'Video uploaded automatically via Discord bot',
                    'tags': ['discord', 'bot', 'upload'],
                    'categoryId': '22'  # People & Blogs
                },
                'status': {
                    'privacyStatus': 'private',  # Start as private for safety
                    'madeForKids': False
                }
            }
            
            # Create media upload object
            media = MediaFileUpload(
                file_path,
                chunksize=-1,
                resumable=True,
                mimetype=file_info.get('mime_type', 'video/mp4')
            )
            
            # Execute upload in thread to avoid blocking
            def upload_video():
                insert_request = youtube.videos().insert(
                    part=','.join(body.keys()),
                    body=body,
                    media_body=media
                )
                return self._resumable_upload(insert_request)
            
            # Run in thread pool
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(None, upload_video)
            
            if response:
                video_id = response['id']
                video_url = f"https://www.youtube.com/watch?v={video_id}"
                logger.info(f"Successfully uploaded video to YouTube: {video_id}")
                
                return {
                    'success': True,
                    'video_id': video_id,
                    'url': video_url,
                    'platform': 'youtube'
                }
            else:
                return {'success': False, 'error': 'Upload failed - no response'}
                
        except Exception as e:
            logger.error(f"YouTube video upload error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _upload_image_as_video(self, youtube, file_path: str, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Convert image to video and upload to YouTube"""
        try:
            # For images, we need to convert to video format
            # This is a simplified approach - in production you might want to use ffmpeg
            return {
                'success': False,
                'error': 'Image uploads to YouTube require video conversion (not implemented in this demo)'
            }
            
        except Exception as e:
            logger.error(f"YouTube image upload error: {e}")
            return {'success': False, 'error': str(e)}
    
    def _resumable_upload(self, insert_request):
        """Execute resumable upload"""
        response = None
        error = None
        retry = 0
        
        while response is None:
            try:
                status, response = insert_request.next_chunk()
                if response is not None:
                    if 'id' in response:
                        return response
                    else:
                        raise Exception(f"Upload failed with unexpected response: {response}")
            except Exception as e:
                if retry < 3:
                    retry += 1
                    logger.warning(f"Upload error (retry {retry}): {e}")
                    continue
                else:
                    raise e
        
        return response
    
    def set_user(self, user_id: str):
        """Set current user for authentication context"""
        self.current_user_id = user_id
