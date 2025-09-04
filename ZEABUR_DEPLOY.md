# Deploying to Zeabur with GitHub Auto-Deploy

This guide explains how to set up automatic deployment from GitHub to Zeabur for the Speech Transcription Tool.

## Prerequisites

1. **GitHub Account**: Your code must be in a GitHub repository
2. **Zeabur Account**: Sign up at [zeabur.com](https://zeabur.com)
3. **Environment Variables**: Prepare your API keys and configuration

## Step 1: Prepare Your GitHub Repository

1. **Fork or Clone** this repository to your GitHub account
2. **Update zeabur.json**: Replace `USERNAME` in the repository URL:
   ```json
   "url": "https://github.com/YOUR_USERNAME/speech-transcribe-tool"
   ```

## Step 2: Set Up Zeabur Project

1. **Login to Zeabur Dashboard**: Go to [dash.zeabur.com](https://dash.zeabur.com)

2. **Create New Project**: Click "New Project"

3. **Connect GitHub**: 
   - Click "Deploy New Service"
   - Select "GitHub"
   - Authorize Zeabur to access your GitHub account
   - Select your repository

4. **Import Configuration**:
   - Zeabur will automatically detect the `zeabur.json` configuration
   - Both backend service and PostgreSQL database will be created

## Step 3: Configure Environment Variables

In your Zeabur project dashboard, set these environment variables for the backend service:

### Required Variables:
```bash
SECRET_KEY=your-secret-key-for-sessions-change-this-in-production
OPENAI_API_KEY=your-openai-api-key
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
ADMIN_EMAIL=your-admin@example.com
```

### Database URL:
The `DATABASE_URL` will be automatically set by Zeabur to connect to the PostgreSQL service.

### Optional Variables:
```bash
OPENAI_API_KEY_TRANSCRIBE=your-transcribe-key  # If you want separate keys
OPENAI_API_KEY_SUMMARY=your-summary-key        # If you want separate keys
HUGGINGFACE_TOKEN=your-hf-token                # If using HuggingFace features
ADMIN_PASSWORD=your-admin-password             # Default: admin123
LOG_LEVEL=INFO
```

## Step 4: Configure Domain and OAuth

1. **Get Your Domain**: 
   - Zeabur will provide a domain like `https://your-project.zeabur.app`
   - Or configure a custom domain

2. **Update Google OAuth**:
   - Go to [Google Cloud Console](https://console.cloud.google.com)
   - Update your OAuth app's authorized redirect URIs:
     ```
     https://your-project.zeabur.app/api/auth/google/callback
     ```

3. **Update Environment Variables**:
   ```bash
   OAUTH_REDIRECT_URL=https://your-project.zeabur.app/api/auth/google/callback
   ```

## Step 5: Enable Auto-Deploy

Auto-deploy is automatically configured! Every time you push to the `main` branch:

1. **GitHub webhook** triggers Zeabur
2. **Zeabur pulls** the latest code
3. **Build process** runs:
   - `uv sync` (install dependencies)
   - `uv run alembic upgrade head` (database migrations)
4. **Service restarts** with new code

## Step 6: Test Your Deployment

1. **Check Build Logs**: Monitor the deployment in Zeabur dashboard
2. **Test Endpoints**:
   - `https://your-project.zeabur.app/` - API root
   - `https://your-project.zeabur.app/docs` - API documentation
   - `https://your-project.zeabur.app/admin` - Admin interface
   - `https://your-project.zeabur.app/health` - Health check

## Database Storage Configuration

This project is configured to store audio files directly in PostgreSQL instead of using S3:

- **Audio files** are stored as binary data in the `audio_files` table
- **Processed versions** are stored in the `audio_versions` table
- **No external storage** dependencies required

## Troubleshooting

### Build Fails
- Check the build logs in Zeabur dashboard
- Ensure all required environment variables are set
- Verify your `pyproject.toml` dependencies

### Database Connection Issues
- Ensure the PostgreSQL service is running
- Check that `DATABASE_URL` is automatically set by Zeabur
- Verify database migrations ran successfully

### OAuth Issues
- Verify Google OAuth redirect URLs match your domain
- Check that `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` are correct
- Ensure `OAUTH_REDIRECT_URL` matches your actual domain

### Performance Considerations
- **Binary Storage**: Large audio files are stored in PostgreSQL
- **Memory Usage**: Monitor memory usage for large file uploads
- **Scaling**: Consider upgrading Zeabur plan for high-volume usage

## Monitoring and Logs

1. **Application Logs**: Available in Zeabur dashboard
2. **Database Metrics**: Monitor PostgreSQL performance
3. **API Monitoring**: Check endpoint response times
4. **Health Checks**: Automated via Docker HEALTHCHECK

## Manual Deployment (Alternative)

If you prefer manual deployment:

1. Build locally: `docker build -t speech-transcribe-tool .`
2. Push to registry: `docker push your-registry/speech-transcribe-tool`
3. Deploy to Zeabur using container deployment option

## Support

- **Zeabur Documentation**: [docs.zeabur.com](https://docs.zeabur.com)
- **GitHub Issues**: Report issues in your repository
- **Discord**: Join Zeabur community for support