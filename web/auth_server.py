"""
Web server for handling OAuth callbacks
"""

import logging
import asyncio
from aiohttp import web, web_request
from auth.oauth_manager import OAuthManager

logger = logging.getLogger(__name__)

class AuthServer:
    """Web server for handling OAuth authentication callbacks"""
    
    def __init__(self):
        self.oauth_manager = OAuthManager()
        self.app = web.Application()
        self.setup_routes()
    
    def setup_routes(self):
        """Setup web routes for OAuth callbacks"""
        self.app.router.add_get('/', self.index)
        self.app.router.add_get('/auth/youtube/callback', self.youtube_callback)
        self.app.router.add_get('/auth/instagram/callback', self.instagram_callback)
        self.app.router.add_get('/auth/tiktok/callback', self.tiktok_callback)
        self.app.router.add_get('/auth/snapchat/callback', self.snapchat_callback)
        self.app.router.add_get('/auth/success', self.auth_success)
        self.app.router.add_get('/auth/error', self.auth_error)
    
    async def index(self, request: web_request.Request) -> web.Response:
        """Home page"""
        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Discord Social Media Bot</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 40px; }
                .container { max-width: 600px; margin: 0 auto; }
                h1 { color: #5865F2; }
                .info { background: #f0f0f0; padding: 20px; border-radius: 8px; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>Discord Social Media Bot</h1>
                <div class="info">
                    <h2>Authentication Server</h2>
                    <p>This server handles OAuth authentication for the Discord bot.</p>
                    <p>To authenticate with social media platforms, use the <code>!auth</code> command in Discord.</p>
                    <h3>Supported Platforms:</h3>
                    <ul>
                        <li>YouTube</li>
                        <li>Instagram</li>
                        <li>TikTok</li>
                        <li>Snapchat</li>
                    </ul>
                </div>
            </div>
        </body>
        </html>
        """
        return web.Response(text=html, content_type='text/html')
    
    async def youtube_callback(self, request: web_request.Request) -> web.Response:
        """Handle YouTube OAuth callback"""
        return await self._handle_callback(request, 'youtube')
    
    async def instagram_callback(self, request: web_request.Request) -> web.Response:
        """Handle Instagram OAuth callback"""
        return await self._handle_callback(request, 'instagram')
    
    async def tiktok_callback(self, request: web_request.Request) -> web.Response:
        """Handle TikTok OAuth callback"""
        return await self._handle_callback(request, 'tiktok')
    
    async def snapchat_callback(self, request: web_request.Request) -> web.Response:
        """Handle Snapchat OAuth callback"""
        return await self._handle_callback(request, 'snapchat')
    
    async def _handle_callback(self, request: web_request.Request, platform: str) -> web.Response:
        """Generic callback handler for all platforms"""
        try:
            # Get authorization code and state from query parameters
            code = request.query.get('code')
            state = request.query.get('state')
            error = request.query.get('error')
            
            if error:
                logger.error(f"{platform} OAuth error: {error}")
                return web.HTTPFound(f'/auth/error?platform={platform}&error={error}')
            
            if not code or not state:
                logger.error(f"{platform} callback missing code or state")
                return web.HTTPFound(f'/auth/error?platform={platform}&error=missing_parameters')
            
            # Handle the callback
            success = await self.oauth_manager.handle_callback(platform, code, state)
            
            if success:
                logger.info(f"Successfully authenticated {platform}")
                return web.HTTPFound(f'/auth/success?platform={platform}')
            else:
                logger.error(f"Failed to authenticate {platform}")
                return web.HTTPFound(f'/auth/error?platform={platform}&error=authentication_failed')
                
        except Exception as e:
            logger.error(f"Error in {platform} callback: {e}")
            return web.HTTPFound(f'/auth/error?platform={platform}&error=server_error')
    
    async def auth_success(self, request: web_request.Request) -> web.Response:
        """Success page for completed authentication"""
        platform = request.query.get('platform', 'Unknown')
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Authentication Successful</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; text-align: center; }}
                .container {{ max-width: 600px; margin: 0 auto; }}
                .success {{ color: #28a745; }}
                .platform {{ color: #5865F2; text-transform: capitalize; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1 class="success">✅ Authentication Successful!</h1>
                <p>You have successfully authenticated with <strong class="platform">{platform}</strong>.</p>
                <p>You can now close this window and return to Discord.</p>
                <p>Use the <code>!upload</code> command to start uploading files!</p>
            </div>
        </body>
        </html>
        """
        return web.Response(text=html, content_type='text/html')
    
    async def auth_error(self, request: web_request.Request) -> web.Response:
        """Error page for failed authentication"""
        platform = request.query.get('platform', 'Unknown')
        error = request.query.get('error', 'Unknown error')
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Authentication Failed</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; text-align: center; }}
                .container {{ max-width: 600px; margin: 0 auto; }}
                .error {{ color: #dc3545; }}
                .platform {{ color: #5865F2; text-transform: capitalize; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1 class="error">❌ Authentication Failed</h1>
                <p>Failed to authenticate with <strong class="platform">{platform}</strong>.</p>
                <p><strong>Error:</strong> {error}</p>
                <p>Please try again using the <code>!auth {platform}</code> command in Discord.</p>
                <p>If the problem persists, please check your bot configuration.</p>
            </div>
        </body>
        </html>
        """
        return web.Response(text=html, content_type='text/html')
    
    async def start(self):
        """Start the web server"""
        try:
            runner = web.AppRunner(self.app)
            await runner.setup()
            
            site = web.TCPSite(runner, '0.0.0.0', 5000)
            await site.start()
            
            logger.info("OAuth authentication server started on http://0.0.0.0:5000")
            
        except Exception as e:
            logger.error(f"Failed to start auth server: {e}")
            raise
