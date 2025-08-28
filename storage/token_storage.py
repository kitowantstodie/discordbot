"""
Token storage management for OAuth tokens
"""

import json
import os
import asyncio
import logging
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class TokenStorage:
    """Manages storage and retrieval of OAuth tokens"""
    
    def __init__(self, storage_path: str = './data/tokens.json'):
        self.storage_path = storage_path
        self.tokens = {}
        self._lock = asyncio.Lock()
        self._ensure_storage_dir()
    
    def _ensure_storage_dir(self):
        """Ensure storage directory exists"""
        try:
            storage_dir = os.path.dirname(self.storage_path)
            if storage_dir and not os.path.exists(storage_dir):
                os.makedirs(storage_dir, exist_ok=True)
        except Exception as e:
            logger.error(f"Error creating storage directory: {e}")
    
    async def load_tokens(self):
        """Load tokens from storage file"""
        async with self._lock:
            try:
                if os.path.exists(self.storage_path):
                    with open(self.storage_path, 'r') as file:
                        self.tokens = json.load(file)
                    logger.info(f"Loaded tokens from {self.storage_path}")
                else:
                    self.tokens = {}
                    logger.info("No existing token file found, starting fresh")
            except Exception as e:
                logger.error(f"Error loading tokens: {e}")
                self.tokens = {}
    
    async def save_tokens(self):
        """Save tokens to storage file"""
        async with self._lock:
            try:
                with open(self.storage_path, 'w') as file:
                    json.dump(self.tokens, file, indent=2, default=str)
                logger.debug(f"Saved tokens to {self.storage_path}")
            except Exception as e:
                logger.error(f"Error saving tokens: {e}")
    
    async def store_tokens(self, user_id: str, platform: str, tokens: Dict[str, Any]):
        """Store tokens for a user and platform"""
        try:
            # Add timestamp for tracking
            tokens['stored_at'] = datetime.utcnow().isoformat()
            
            # Calculate expiry time if expires_in is provided
            if 'expires_in' in tokens:
                expires_at = datetime.utcnow() + timedelta(seconds=int(tokens['expires_in']))
                tokens['expires_at'] = expires_at.isoformat()
            
            # Initialize user storage if needed
            if user_id not in self.tokens:
                self.tokens[user_id] = {}
            
            # Store tokens
            self.tokens[user_id][platform] = tokens
            
            # Save to file
            await self.save_tokens()
            
            logger.info(f"Stored {platform} tokens for user {user_id}")
            
        except Exception as e:
            logger.error(f"Error storing tokens for {user_id}/{platform}: {e}")
            raise
    
    async def get_tokens(self, user_id: str, platform: str) -> Optional[Dict[str, Any]]:
        """Get tokens for a user and platform"""
        try:
            # Load tokens if not already loaded
            if not self.tokens:
                await self.load_tokens()
            
            if user_id not in self.tokens:
                return None
            
            if platform not in self.tokens[user_id]:
                return None
            
            tokens = self.tokens[user_id][platform].copy()
            
            # Check if tokens are expired
            if self._are_tokens_expired(tokens):
                logger.warning(f"Tokens for {user_id}/{platform} are expired")
                # Don't return expired tokens unless they have a refresh token
                if 'refresh_token' not in tokens:
                    return None
            
            return tokens
            
        except Exception as e:
            logger.error(f"Error getting tokens for {user_id}/{platform}: {e}")
            return None
    
    async def delete_tokens(self, user_id: str, platform: str = None):
        """Delete tokens for a user (and optionally specific platform)"""
        try:
            if user_id not in self.tokens:
                return
            
            if platform:
                # Delete specific platform tokens
                if platform in self.tokens[user_id]:
                    del self.tokens[user_id][platform]
                    logger.info(f"Deleted {platform} tokens for user {user_id}")
            else:
                # Delete all tokens for user
                del self.tokens[user_id]
                logger.info(f"Deleted all tokens for user {user_id}")
            
            # Save changes
            await self.save_tokens()
            
        except Exception as e:
            logger.error(f"Error deleting tokens for {user_id}/{platform}: {e}")
    
    async def get_all_user_tokens(self, user_id: str) -> Dict[str, Dict[str, Any]]:
        """Get all platform tokens for a user"""
        try:
            if not self.tokens:
                await self.load_tokens()
            
            return self.tokens.get(user_id, {})
            
        except Exception as e:
            logger.error(f"Error getting all tokens for user {user_id}: {e}")
            return {}
    
    async def list_authenticated_users(self) -> Dict[str, list]:
        """Get list of all authenticated users and their platforms"""
        try:
            if not self.tokens:
                await self.load_tokens()
            
            result = {}
            for user_id, platforms in self.tokens.items():
                valid_platforms = []
                for platform, tokens in platforms.items():
                    if not self._are_tokens_expired(tokens):
                        valid_platforms.append(platform)
                if valid_platforms:
                    result[user_id] = valid_platforms
            
            return result
            
        except Exception as e:
            logger.error(f"Error listing authenticated users: {e}")
            return {}
    
    def _are_tokens_expired(self, tokens: Dict[str, Any]) -> bool:
        """Check if tokens are expired"""
        try:
            if 'expires_at' not in tokens:
                return False  # No expiry info, assume valid
            
            expires_at = datetime.fromisoformat(tokens['expires_at'])
            return datetime.utcnow() >= expires_at
            
        except Exception as e:
            logger.error(f"Error checking token expiry: {e}")
            return False  # Assume valid if we can't check
    
    async def cleanup_expired_tokens(self):
        """Remove expired tokens that cannot be refreshed"""
        try:
            if not self.tokens:
                await self.load_tokens()
            
            users_to_remove = []
            
            for user_id, platforms in self.tokens.items():
                platforms_to_remove = []
                
                for platform, tokens in platforms.items():
                    if self._are_tokens_expired(tokens) and 'refresh_token' not in tokens:
                        platforms_to_remove.append(platform)
                
                # Remove expired platforms
                for platform in platforms_to_remove:
                    del platforms[platform]
                    logger.info(f"Cleaned up expired {platform} tokens for user {user_id}")
                
                # Mark user for removal if no platforms left
                if not platforms:
                    users_to_remove.append(user_id)
            
            # Remove users with no valid tokens
            for user_id in users_to_remove:
                del self.tokens[user_id]
                logger.info(f"Removed user {user_id} (no valid tokens)")
            
            # Save changes if any cleanup occurred
            if users_to_remove or any(platforms_to_remove for platforms_to_remove in [[] for _ in self.tokens.values()]):
                await self.save_tokens()
                
        except Exception as e:
            logger.error(f"Error during token cleanup: {e}")
