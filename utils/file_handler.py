"""
File handling utilities for Discord attachments
"""

import os
import tempfile
import logging
import aiohttp
import aiofiles
from typing import Dict, Any, List
import mimetypes

logger = logging.getLogger(__name__)

class FileHandler:
    """Handles file downloads and validation for Discord attachments"""
    
    # Supported file formats
    SUPPORTED_VIDEO_FORMATS = {
        '.mp4': 'video/mp4',
        '.mov': 'video/quicktime',
        '.avi': 'video/x-msvideo',
        '.mkv': 'video/x-matroska',
        '.webm': 'video/webm'
    }
    
    SUPPORTED_IMAGE_FORMATS = {
        '.png': 'image/png',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.gif': 'image/gif',
        '.webp': 'image/webp'
    }
    
    # Platform-specific requirements
    PLATFORM_REQUIREMENTS = {
        'youtube': {
            'max_size': 128 * 1024 * 1024 * 1024,  # 128GB
            'video_formats': ['.mp4', '.mov', '.avi', '.mkv', '.webm'],
            'image_formats': ['.png', '.jpg', '.jpeg', '.gif'],
            'max_duration': 12 * 60 * 60  # 12 hours
        },
        'instagram': {
            'max_size': 4 * 1024 * 1024 * 1024,  # 4GB
            'video_formats': ['.mp4', '.mov'],
            'image_formats': ['.png', '.jpg', '.jpeg'],
            'max_duration': 60 * 60,  # 60 minutes
            'min_resolution': (600, 315),
            'max_resolution': (1936, 1936)
        },
        'tiktok': {
            'max_size': 287 * 1024 * 1024,  # 287MB
            'video_formats': ['.mp4', '.mov'],
            'image_formats': [],  # TikTok doesn't support image uploads
            'max_duration': 10 * 60,  # 10 minutes
            'min_resolution': (540, 960),
            'max_resolution': (1080, 1920)
        },
        'snapchat': {
            'max_size': 32 * 1024 * 1024,  # 32MB
            'video_formats': ['.mp4', '.mov'],
            'image_formats': ['.png', '.jpg', '.jpeg'],
            'max_duration': 3 * 60,  # 3 minutes
            'min_resolution': (300, 300),
            'max_resolution': (1080, 1920)
        }
    }
    
    async def download_attachment(self, attachment) -> str:
        """Download Discord attachment to temporary file"""
        try:
            # Create temporary file
            file_extension = os.path.splitext(attachment.filename)[1].lower()
            temp_file = tempfile.NamedTemporaryFile(
                delete=False,
                suffix=file_extension,
                prefix='discord_bot_'
            )
            temp_path = temp_file.name
            temp_file.close()
            
            # Download file
            async with aiohttp.ClientSession() as session:
                async with session.get(attachment.url) as response:
                    if response.status == 200:
                        async with aiofiles.open(temp_path, 'wb') as file:
                            async for chunk in response.content.iter_chunked(8192):
                                await file.write(chunk)
                        
                        logger.info(f"Downloaded attachment to: {temp_path}")
                        return temp_path
                    else:
                        raise Exception(f"Failed to download attachment: {response.status}")
                        
        except Exception as e:
            logger.error(f"Error downloading attachment: {e}")
            if os.path.exists(temp_path):
                os.unlink(temp_path)
            raise
    
    async def validate_file(self, file_path: str, platforms: List[str]) -> Dict[str, Any]:
        """Validate file against platform requirements"""
        try:
            if not os.path.exists(file_path):
                return {
                    'valid': False,
                    'error': 'File does not exist'
                }
            
            # Get file info
            file_info = await self._get_file_info(file_path)
            
            # Check each platform
            validation_errors = []
            supported_platforms = []
            
            for platform in platforms:
                validation = await self._validate_for_platform(file_info, platform)
                if validation['valid']:
                    supported_platforms.append(platform)
                else:
                    validation_errors.append(f"{platform}: {validation['error']}")
            
            if not supported_platforms:
                return {
                    'valid': False,
                    'error': f"File not supported by any platform:\n" + "\n".join(validation_errors)
                }
            
            # Update file info with supported platforms
            file_info['supported_platforms'] = supported_platforms
            file_info['validation_errors'] = validation_errors
            file_info['valid'] = True
            
            return file_info
            
        except Exception as e:
            logger.error(f"File validation error: {e}")
            return {
                'valid': False,
                'error': f'Validation failed: {str(e)}'
            }
    
    async def _get_file_info(self, file_path: str) -> Dict[str, Any]:
        """Get detailed file information"""
        try:
            filename = os.path.basename(file_path)
            file_extension = os.path.splitext(filename)[1].lower()
            file_size = os.path.getsize(file_path)
            
            # Determine file type
            if file_extension in self.SUPPORTED_VIDEO_FORMATS:
                file_type = 'video'
                mime_type = self.SUPPORTED_VIDEO_FORMATS[file_extension]
            elif file_extension in self.SUPPORTED_IMAGE_FORMATS:
                file_type = 'image'
                mime_type = self.SUPPORTED_IMAGE_FORMATS[file_extension]
            else:
                # Try to detect mime type
                mime_type, _ = mimetypes.guess_type(file_path)
                if mime_type and mime_type.startswith('video/'):
                    file_type = 'video'
                elif mime_type and mime_type.startswith('image/'):
                    file_type = 'image'
                else:
                    file_type = 'unknown'
            
            return {
                'filename': filename,
                'file_path': file_path,
                'extension': file_extension,
                'size': file_size,
                'type': file_type,
                'mime_type': mime_type
            }
            
        except Exception as e:
            logger.error(f"Error getting file info: {e}")
            raise
    
    async def _validate_for_platform(self, file_info: Dict[str, Any], platform: str) -> Dict[str, Any]:
        """Validate file for specific platform"""
        try:
            if platform not in self.PLATFORM_REQUIREMENTS:
                return {
                    'valid': False,
                    'error': f'Unknown platform: {platform}'
                }
            
            requirements = self.PLATFORM_REQUIREMENTS[platform]
            
            # Check file size
            if file_info['size'] > requirements['max_size']:
                size_mb = file_info['size'] / (1024 * 1024)
                max_size_mb = requirements['max_size'] / (1024 * 1024)
                return {
                    'valid': False,
                    'error': f'File too large ({size_mb:.1f}MB, max: {max_size_mb:.1f}MB)'
                }
            
            # Check file format
            if file_info['type'] == 'video':
                if file_info['extension'] not in requirements['video_formats']:
                    return {
                        'valid': False,
                        'error': f'Video format {file_info["extension"]} not supported (supported: {", ".join(requirements["video_formats"])})'
                    }
            elif file_info['type'] == 'image':
                if file_info['extension'] not in requirements['image_formats']:
                    return {
                        'valid': False,
                        'error': f'Image format {file_info["extension"]} not supported (supported: {", ".join(requirements["image_formats"])})'
                    }
            else:
                return {
                    'valid': False,
                    'error': f'Unsupported file type: {file_info["type"]}'
                }
            
            # Additional validation could include:
            # - Video duration check
            # - Resolution check
            # - Frame rate check
            # These would require ffmpeg or similar tools
            
            return {
                'valid': True,
                'platform': platform
            }
            
        except Exception as e:
            logger.error(f"Platform validation error for {platform}: {e}")
            return {
                'valid': False,
                'error': f'Validation error: {str(e)}'
            }
    
    @staticmethod
    def cleanup_file(file_path: str):
        """Clean up temporary file"""
        try:
            if os.path.exists(file_path):
                os.unlink(file_path)
                logger.info(f"Cleaned up temporary file: {file_path}")
        except Exception as e:
            logger.error(f"Error cleaning up file {file_path}: {e}")
