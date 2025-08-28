#!/usr/bin/env python3
"""
Discord Social Media Upload Bot
Main entry point for the bot application
"""

import asyncio
import logging
import os
from dotenv import load_dotenv
from bot import SocialMediaBot
from web.auth_server import AuthServer

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

async def main():
    """Main function to start the bot and auth server"""
    try:
        # Start the OAuth authentication server
        auth_server = AuthServer()
        await auth_server.start()
        
        # Initialize and start the Discord bot
        bot = SocialMediaBot()
        
        # Get Discord bot token from environment
        discord_token = os.getenv('DISCORD_BOT_TOKEN')
        if not discord_token:
            raise ValueError("DISCORD_BOT_TOKEN environment variable is required")
        
        logger.info("Starting Discord bot...")
        await bot.start(discord_token)
        
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Error starting bot: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())
