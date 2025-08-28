# Discord Social Media Upload Bot

## Overview

This is a Discord bot application that enables users to upload media content to multiple social media platforms (YouTube, Instagram, TikTok, and Snapchat) directly from Discord. The bot handles OAuth authentication, file processing, and platform-specific upload requirements through a modular architecture.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

The application follows a modular, event-driven architecture built around a Discord bot with the following key components:

### Core Architecture
- **Discord Bot Framework**: Built using discord.py for Discord integration
- **Asynchronous Processing**: Fully async/await based for handling concurrent operations
- **OAuth Authentication**: Centralized OAuth management for all social media platforms
- **File Handling**: Robust file validation and processing system
- **Web Server**: Separate aiohttp server for OAuth callback handling

### Authentication Flow
The system uses OAuth 2.0 for all platform integrations with a state-based security model:
- Users initiate authentication through Discord commands
- Bot generates secure state tokens and OAuth URLs
- External web server handles OAuth callbacks
- Tokens are securely stored in JSON format with file-based persistence

## Key Components

### Bot Core (`bot.py`)
- Main Discord bot class extending commands.Bot
- Integrates all platform uploaders and utilities
- Handles Discord interactions and command processing
- Manages bot lifecycle and initialization

### Platform Uploaders (`platforms/`)
Each platform has its own dedicated uploader class:
- **YouTubeUploader**: Uses Google API client for YouTube Data API v3
- **InstagramUploader**: Implements Instagram Basic Display API
- **TikTokUploader**: Integrates with TikTok API for Business
- **SnapchatUploader**: Uses Snapchat Kit API

All uploaders follow a consistent interface with authentication checking and upload methods.

### Authentication System (`auth/`)
- **OAuthManager**: Centralized OAuth flow management
- State-based security with random token generation
- Platform-specific OAuth URL generation
- Token validation and refresh handling

### Storage Layer (`storage/`)
- **TokenStorage**: File-based token persistence using JSON
- Async file operations with proper locking
- Automatic directory creation and error handling
- Token expiration and refresh management

### Web Server (`web/`)
- **AuthServer**: aiohttp-based web server for OAuth callbacks
- Handles platform-specific callback routes
- Success/error page handling
- Clean separation from Discord bot logic

### Utilities (`utils/`)
- **FileHandler**: Discord attachment processing and validation
- **Config**: Environment variable management and validation
- Platform-specific file format and size requirements

## Data Flow

1. **User Interaction**: User sends Discord message with media attachment
2. **Authentication Check**: Bot verifies user authentication status for target platforms
3. **File Processing**: FileHandler validates and processes Discord attachments
4. **Upload Orchestration**: Platform-specific uploaders handle media upload
5. **Status Reporting**: Bot reports upload success/failure back to Discord

### OAuth Flow
1. User requests authentication via Discord command
2. Bot generates secure state token and OAuth URL
3. User completes OAuth flow in browser
4. Web server receives callback and validates state
5. Tokens are stored and user is notified of success

## External Dependencies

### Discord Integration
- discord.py for bot functionality
- Requires DISCORD_BOT_TOKEN environment variable

### Social Media APIs
- **Google APIs**: YouTube Data API v3 with OAuth 2.0
- **Meta APIs**: Instagram Basic Display API
- **TikTok APIs**: TikTok API for Business
- **Snapchat APIs**: Snapchat Kit API

### Web Framework
- aiohttp for OAuth callback server
- Async HTTP operations for platform API calls

### File Processing
- tempfile for temporary file management
- aiofiles for async file operations
- mimetypes for file type validation

## Deployment Strategy

### Environment Configuration
The application requires multiple environment variables for API credentials:
- Discord bot token
- OAuth client credentials for each platform
- Web server configuration (host, port, base URL)
- Storage path configuration

### Concurrent Services
The application runs two concurrent services:
- Discord bot for user interactions
- Web server for OAuth callbacks

### Storage Requirements
- File-based token storage (./data/tokens.json by default)
- Temporary file space for Discord attachment processing
- No database requirements (uses JSON file storage)

### Security Considerations
- State tokens for OAuth security
- Secure token storage with file permissions
- Environment variable based credential management
- No sensitive data in code repository

The architecture prioritizes modularity, allowing easy addition of new platforms and modification of existing functionality without affecting other components.