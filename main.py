    #!/usr/bin/env python3
    """
    Discord Social Media Upload Bot
    Main entry point for the bot application
    """

    import asyncio
    import logging
    import os
    from dotenv import load_dotenv
    from aiohttp import web  # <-- This line was missing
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
        # This is the important part!
        # The AuthServer needs a new route to listen for pings.
        class CustomAuthServer(AuthServer):
            async def start(self):
                # This is your existing start method from the AuthServer class
                # We are just adding one line to it.
                self.app.router.add_get('/ping', self.ping)
                runner = web.AppRunner(self.app)
                await runner.setup()
                site = web.TCPSite(runner, '0.0.0.0', 8080)
                await site.start()
                logger.info("Auth server started on http://0.0.0.0:8080")

            # This is the new method for handling the ping requests.
            async def ping(self, request):
                return web.Response(text="Bot is awake!")

        async def main_with_custom_server():
            try:
                auth_server = CustomAuthServer()
                await auth_server.start()

                bot = SocialMediaBot()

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

        asyncio.run(main_with_custom_server())