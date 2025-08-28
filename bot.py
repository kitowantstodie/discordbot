"""
Discord bot implementation for social media uploads
"""

import discord
from discord.ext import commands
import asyncio
import logging
import tempfile
import os
from typing import List, Optional

from platforms.youtube import YouTubeUploader
from platforms.instagram import InstagramUploader
from platforms.tiktok import TikTokUploader
from platforms.snapchat import SnapchatUploader
from utils.file_handler import FileHandler
from utils.config import Config
from auth.oauth_manager import OAuthManager

logger = logging.getLogger(__name__)

class SocialMediaBot(commands.Bot):
    """Discord bot for uploading content to social media platforms"""
    
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        
        super().__init__(
            command_prefix='!',
            intents=intents,
            description='Social Media Upload Bot'
        )
        
        self.config = Config()
        self.oauth_manager = OAuthManager()
        self.file_handler = FileHandler()
        
        # Initialize platform uploaders
        self.youtube = YouTubeUploader(self.oauth_manager)
        self.instagram = InstagramUploader(self.oauth_manager)
        self.tiktok = TikTokUploader(self.oauth_manager)
        self.snapchat = SnapchatUploader(self.oauth_manager)
        
        # Add commands
        self.add_commands()
    
    async def on_ready(self):
        """Called when the bot is ready"""
        logger.info(f'{self.user} has connected to Discord!')
        await self.change_presence(activity=discord.Activity(
            type=discord.ActivityType.watching,
            name="for !upload commands"
        ))
    
    async def on_command_error(self, ctx, error):
        """Handle command errors"""
        if isinstance(error, commands.CommandNotFound):
            return
        
        logger.error(f"Command error: {error}")
        await ctx.send(f"❌ An error occurred: {str(error)}")
    
    def add_commands(self):
        """Add bot commands"""
        
        @self.command(name='upload')
        async def upload_command(ctx, *platforms):
            """Upload attached files to specified social media platforms"""
            await self.handle_upload(ctx, platforms)
        
        @self.command(name='auth')
        async def auth_command(ctx, platform: str):
            """Authenticate with a social media platform"""
            await self.handle_auth(ctx, platform)
        
        @self.command(name='status')
        async def status_command(ctx):
            """Check authentication status for all platforms"""
            await self.handle_status(ctx)
        
        @self.command(name='help_upload')
        async def help_command(ctx):
            """Show help information"""
            await self.handle_help(ctx)
    
    async def handle_upload(self, ctx, platforms):
        """Handle file upload command"""
        try:
            # Check if user has attachments
            if not ctx.message.attachments:
                await ctx.send("❌ Please attach a file to upload!")
                return
            
            # Default to all platforms if none specified
            if not platforms:
                platforms = ['youtube', 'instagram', 'tiktok', 'snapchat']
            
            # Validate platforms
            valid_platforms = ['youtube', 'instagram', 'tiktok', 'snapchat']
            platforms = [p.lower() for p in platforms if p.lower() in valid_platforms]
            
            if not platforms:
                await ctx.send(f"❌ Invalid platforms. Available: {', '.join(valid_platforms)}")
                return
            
            # Process each attachment
            for attachment in ctx.message.attachments:
                await self.process_attachment(ctx, attachment, platforms)
                
        except Exception as e:
            logger.error(f"Upload error: {e}")
            await ctx.send(f"❌ Upload failed: {str(e)}")
    
    async def process_attachment(self, ctx, attachment, platforms: List[str]):
        """Process a single attachment for upload"""
        try:
            # Send initial message
            embed = discord.Embed(
                title="🔄 Processing Upload",
                description=f"Uploading `{attachment.filename}` to {', '.join(platforms)}...",
                color=0x00ff00
            )
            message = await ctx.send(embed=embed)
            
            # Download and validate file
            temp_file = await self.file_handler.download_attachment(attachment)
            file_info = await self.file_handler.validate_file(temp_file, platforms)
            
            if not file_info['valid']:
                await message.edit(embed=discord.Embed(
                    title="❌ Invalid File",
                    description=file_info['error'],
                    color=0xff0000
                ))
                return
            
            # Upload to each platform
            results = {}
            for platform in platforms:
                try:
                    result = await self.upload_to_platform(platform, temp_file, file_info)
                    results[platform] = result
                except Exception as e:
                    logger.error(f"Error uploading to {platform}: {e}")
                    results[platform] = {'success': False, 'error': str(e)}
            
            # Update message with results
            await self.send_upload_results(message, attachment.filename, results)
            
            # Clean up temporary file
            if os.path.exists(temp_file):
                os.unlink(temp_file)
                
        except Exception as e:
            logger.error(f"Process attachment error: {e}")
            await ctx.send(f"❌ Failed to process {attachment.filename}: {str(e)}")
    
    async def upload_to_platform(self, platform: str, file_path: str, file_info: dict):
        """Upload file to specific platform"""
        uploaders = {
            'youtube': self.youtube,
            'instagram': self.instagram,
            'tiktok': self.tiktok,
            'snapchat': self.snapchat
        }
        
        uploader = uploaders.get(platform)
        if not uploader:
            raise ValueError(f"Unknown platform: {platform}")
        
        # Check authentication
        if not await uploader.is_authenticated():
            raise ValueError(f"Not authenticated with {platform}. Use !auth {platform}")
        
        # Upload file
        return await uploader.upload(file_path, file_info)
    
    async def send_upload_results(self, message, filename: str, results: dict):
        """Send upload results embed"""
        success_count = sum(1 for r in results.values() if r.get('success'))
        total_count = len(results)
        
        if success_count == total_count:
            color = 0x00ff00  # Green
            title = "✅ Upload Successful"
        elif success_count > 0:
            color = 0xffff00  # Yellow
            title = "⚠️ Partial Success"
        else:
            color = 0xff0000  # Red
            title = "❌ Upload Failed"
        
        embed = discord.Embed(
            title=title,
            description=f"Upload results for `{filename}`",
            color=color
        )
        
        for platform, result in results.items():
            if result.get('success'):
                value = f"✅ Uploaded successfully"
                if result.get('url'):
                    value += f"\n[View Post]({result['url']})"
            else:
                value = f"❌ {result.get('error', 'Unknown error')}"
            
            embed.add_field(
                name=platform.title(),
                value=value,
                inline=True
            )
        
        await message.edit(embed=embed)
    
    async def handle_auth(self, ctx, platform: str):
        """Handle authentication command"""
        try:
            platform = platform.lower()
            valid_platforms = ['youtube', 'instagram', 'tiktok', 'snapchat']
            
            if platform not in valid_platforms:
                await ctx.send(f"❌ Invalid platform. Available: {', '.join(valid_platforms)}")
                return
            
            # Generate OAuth URL
            auth_url = await self.oauth_manager.get_auth_url(platform, str(ctx.author.id))
            
            embed = discord.Embed(
                title=f"🔐 Authenticate with {platform.title()}",
                description=f"Click the link below to authenticate:\n[Authorize Bot]({auth_url})",
                color=0x0099ff
            )
            embed.add_field(
                name="Instructions",
                value="1. Click the authorization link\n2. Sign in to your account\n3. Grant permissions\n4. Return to Discord",
                inline=False
            )
            
            await ctx.author.send(embed=embed)
            await ctx.send(f"📧 Authentication link sent to your DMs for {platform.title()}!")
            
        except Exception as e:
            logger.error(f"Auth error: {e}")
            await ctx.send(f"❌ Authentication failed: {str(e)}")
    
    async def handle_status(self, ctx):
        """Handle status command"""
        try:
            platforms = {
                'YouTube': self.youtube,
                'Instagram': self.instagram,
                'TikTok': self.tiktok,
                'Snapchat': self.snapchat
            }
            
            embed = discord.Embed(
                title="🔍 Authentication Status",
                color=0x0099ff
            )
            
            for name, uploader in platforms.items():
                is_auth = await uploader.is_authenticated()
                status = "✅ Connected" if is_auth else "❌ Not Connected"
                embed.add_field(name=name, value=status, inline=True)
            
            await ctx.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Status error: {e}")
            await ctx.send(f"❌ Status check failed: {str(e)}")
    
    async def handle_help(self, ctx):
        """Handle help command"""
        embed = discord.Embed(
            title="📖 Social Media Upload Bot Help",
            description="Upload your content to multiple social media platforms!",
            color=0x0099ff
        )
        
        embed.add_field(
            name="!upload [platforms...]",
            value="Upload attached file to specified platforms\nExample: `!upload youtube instagram`\nLeave empty for all platforms",
            inline=False
        )
        
        embed.add_field(
            name="!auth <platform>",
            value="Authenticate with a platform\nExample: `!auth youtube`",
            inline=False
        )
        
        embed.add_field(
            name="!status",
            value="Check authentication status for all platforms",
            inline=False
        )
        
        embed.add_field(
            name="Supported Platforms",
            value="• YouTube (videos/images)\n• Instagram (videos/images)\n• TikTok (videos)\n• Snapchat (videos/images)",
            inline=False
        )
        
        embed.add_field(
            name="Supported Formats",
            value="• Videos: MP4, MOV, AVI\n• Images: PNG, JPG, JPEG, GIF\n• Max file size: 100MB",
            inline=False
        )
        
        await ctx.send(embed=embed)
