# Ollama Setup Guide for Offline Deployment Mode

**Date**: 2025-11-15
**Purpose**: Enable offline proprietary RAG mode using local LLM inference

---

## Overview

Ollama is a lightweight, cross-platform tool for running large language models locally. It provides an OpenAI-compatible REST API, making it easy to integrate with existing applications.

**Benefits**:
- ✅ Runs completely offline (no internet required)
- ✅ Cross-platform (macOS, Windows, Linux)
- ✅ OpenAI-compatible API
- ✅ Free and open-source
- ✅ Low resource requirements with optimized models
- ✅ Privacy-focused (all data stays local)

---

## System Requirements

### Minimum Requirements
- **RAM**: 8 GB (for Llama 3.2 3B model)
- **Storage**: 2.5 GB free space for model files
- **OS**: macOS 11+, Windows 10+, or Linux (Ubuntu 20.04+)

### Recommended Requirements
- **RAM**: 16 GB or more
- **Storage**: 10 GB free space (for multiple models)
- **CPU**: Modern multi-core processor (Intel i5/AMD Ryzen 5 or better)
- **GPU**: Not required, but NVIDIA GPU with CUDA support will significantly improve performance

---

## Installation

### macOS

#### Method 1: Download Installer (Recommended)
```bash
# Download from official website
open https://ollama.com/download

# Or use direct link
curl -L https://ollama.com/download/Ollama-darwin.zip -o ~/Downloads/Ollama.zip
unzip ~/Downloads/Ollama.zip -d /Applications/
```

#### Method 2: Using Homebrew
```bash
brew install ollama
```

#### Method 3: Using Install Script
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

#### Verify Installation
```bash
# Check if Ollama is running
ollama --version

# Should output something like: ollama version 0.1.x
```

---

### Windows

#### Method 1: Download Installer (Recommended)
1. Visit https://ollama.com/download
2. Download `OllamaSetup.exe`
3. Run the installer
4. Follow the installation wizard
5. Ollama will start automatically as a Windows service

#### Method 2: Using Windows Package Manager (winget)
```powershell
winget install Ollama.Ollama
```

#### Verify Installation
```powershell
# Open PowerShell or Command Prompt
ollama --version

# Check if service is running
Get-Service -Name "Ollama"
```

---

### Linux

#### Ubuntu/Debian
```bash
# Download and run install script
curl -fsSL https://ollama.com/install.sh | sh

# The script will:
# 1. Download Ollama binary
# 2. Install systemd service
# 3. Start Ollama automatically
```

#### Arch Linux
```bash
# Using yay (AUR helper)
yay -S ollama

# Or using paru
paru -S ollama
```

#### Fedora/RHEL/CentOS
```bash
# Download and run install script
curl -fsSL https://ollama.com/install.sh | sh
```

#### Verify Installation
```bash
# Check version
ollama --version

# Check service status
systemctl status ollama

# If not running, start it
sudo systemctl start ollama
sudo systemctl enable ollama  # Start on boot
```

---

## Pulling the Llama 3.2 3B Model

After installing Ollama, you need to download the language model:

```bash
# Pull Llama 3.2 3B (recommended for this application)
ollama pull llama3.2:3b

# This will download approximately 2 GB
# Download time depends on your internet speed
```

### Verify Model is Available
```bash
# List all installed models
ollama list

# Expected output:
# NAME              ID              SIZE      MODIFIED
# llama3.2:3b      abc123def456    2.0 GB    2 minutes ago
```

---

## Testing Ollama

### Basic Chat Test
```bash
# Test the model with a simple chat
ollama run llama3.2:3b "What is the capital of France?"

# Expected output: Paris
```

### API Health Check
```bash
# Test the REST API endpoint
curl http://localhost:11434/api/tags

# Expected output (JSON):
# {
#   "models": [
#     {
#       "name": "llama3.2:3b",
#       "modified_at": "2025-11-15T10:30:00Z",
#       "size": 2048576000
#     }
#   ]
# }
```

### API Generation Test
```bash
# Test text generation via API
curl -X POST http://localhost:11434/api/generate \
  -H "Content-Type: application/json" \
  -d '{
    "model": "llama3.2:3b",
    "prompt": "Explain photosynthesis in one sentence.",
    "stream": false
  }'

# Should return JSON with generated text
```

---

## Configuration

### Default Settings
Ollama runs with these default settings:
- **Host**: `localhost` (127.0.0.1)
- **Port**: `11434`
- **API Endpoint**: `http://localhost:11434`
- **Model Storage**:
  - macOS: `~/.ollama/models`
  - Linux: `/usr/share/ollama/.ollama/models`
  - Windows: `%USERPROFILE%\.ollama\models`

### Changing Port (Optional)
If port 11434 is already in use:

**macOS/Linux**:
```bash
# Edit environment variable
export OLLAMA_HOST=0.0.0.0:11435

# Restart Ollama
sudo systemctl restart ollama  # Linux
# Or quit and restart Ollama.app  # macOS
```

**Windows**:
```powershell
# Set environment variable
[System.Environment]::SetEnvironmentVariable('OLLAMA_HOST', '0.0.0.0:11435', 'Machine')

# Restart Ollama service
Restart-Service -Name "Ollama"
```

### Changing Model Storage Location (Optional)
If you need to store models on a different drive:

**macOS/Linux**:
```bash
export OLLAMA_MODELS=/path/to/models
sudo systemctl restart ollama
```

**Windows**:
```powershell
[System.Environment]::SetEnvironmentVariable('OLLAMA_MODELS', 'D:\OllamaModels', 'Machine')
Restart-Service -Name "Ollama"
```

---

## Integration with Application

### Backend Configuration
The application is pre-configured to use Ollama. Verify settings in `backend/app/core/config.py`:

```python
# Ollama Configuration (already set)
OLLAMA_BASE_URL: str = "http://localhost:11434"
OLLAMA_MODEL: str = "llama3.2:3b"
OLLAMA_TIMEOUT: int = 120  # seconds
```

### Update Organization Settings
To enable offline mode for an organization, update the database:

```sql
UPDATE organizations
SET
  deployment_mode = 'offline',
  rag_provider = 'proprietary',
  vector_store_type = 'chromadb',
  llm_provider = 'ollama'
WHERE id = YOUR_ORG_ID;
```

Or use the API (once implemented):
```bash
curl -X PUT http://localhost:8000/api/v1/organizations/{org_id}/deployment-settings \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "deployment_mode": "offline",
    "rag_provider": "proprietary",
    "vector_store_type": "chromadb",
    "llm_provider": "ollama"
  }'
```

---

## Running the Integration Test

Once Ollama is installed and the model is pulled:

```bash
cd backend
source venv/bin/activate
python test_deployment_modes.py
```

### Expected Output
```
================================================================================
TEST 3: Offline + Proprietary RAG (ChromaDB + Ollama)
================================================================================
🔍 Checking Ollama availability...
✅ Ollama is running
✅ Created test organization: Test Org - offline-proprietary (ID: 3)
Deployment settings: mode=offline, provider=proprietary
   Vector store: chromadb, LLM: ollama
✅ Created test team: Test Team (ID: 3)
✅ Created test user: test-org3@example.com (ID: 3)
✅ Created test SOP: Offline Test SOP - ChromaDB Mode (ID: 45)
📤 Ingesting SOP 45 to ChromaDB...
Ingestion result: {'status': 'success', 'sop_id': 45, 'chunks': 1, 'vectors': 1}
💬 Querying bot about the SOP (using Ollama - may take 30-60s)...
✅ Query response received:
   Answer: According to the document, the important notes are:...
   Confidence: high
   Model: llama3.2:3b
   Chunks retrieved: 1

✅ TEST 3 PASSED: Offline-Proprietary mode works correctly with ChromaDB + Ollama
```

---

## Troubleshooting

### Issue 1: Ollama Not Starting

**Symptoms**: `curl: (7) Failed to connect to localhost port 11434`

**Solutions**:

**macOS**:
```bash
# Check if Ollama is running
ps aux | grep ollama

# If not running, start it
open -a Ollama

# Or start from terminal
ollama serve
```

**Linux**:
```bash
# Check service status
systemctl status ollama

# If inactive, start it
sudo systemctl start ollama

# Check logs
journalctl -u ollama -f
```

**Windows**:
```powershell
# Check service status
Get-Service -Name "Ollama"

# If stopped, start it
Start-Service -Name "Ollama"

# Check event logs
Get-EventLog -LogName Application -Source Ollama -Newest 10
```

---

### Issue 2: Model Not Found

**Symptoms**: `Error: model 'llama3.2:3b' not found`

**Solution**:
```bash
# Pull the model
ollama pull llama3.2:3b

# Verify it's installed
ollama list
```

---

### Issue 3: Slow Response Times

**Symptoms**: Queries take 60+ seconds

**Solutions**:
1. **Close other applications** to free up RAM
2. **Use a smaller model** if hardware is limited:
   ```bash
   ollama pull llama3.2:1b  # 1 billion parameters (faster)
   ```
   Then update `backend/app/core/config.py`:
   ```python
   OLLAMA_MODEL: str = "llama3.2:1b"
   ```
3. **Increase timeout** in config if needed:
   ```python
   OLLAMA_TIMEOUT: int = 180  # 3 minutes
   ```

---

### Issue 4: Port Already in Use

**Symptoms**: `Error: bind: address already in use`

**Solution**:
```bash
# Find what's using port 11434
lsof -i :11434  # macOS/Linux
netstat -ano | findstr :11434  # Windows

# Kill the process or change Ollama port (see Configuration section)
```

---

### Issue 5: Out of Memory

**Symptoms**: System freezes, Ollama crashes

**Solutions**:
1. **Use a smaller model**:
   ```bash
   ollama pull llama3.2:1b
   ```
2. **Increase swap space** (Linux):
   ```bash
   sudo fallocate -l 8G /swapfile
   sudo chmod 600 /swapfile
   sudo mkswap /swapfile
   sudo swapon /swapfile
   ```
3. **Close other applications**

---

## Advanced Configuration

### GPU Acceleration (NVIDIA only)

If you have an NVIDIA GPU with CUDA support:

1. **Install NVIDIA drivers and CUDA**:
   - Visit https://developer.nvidia.com/cuda-downloads
   - Install CUDA 12.0 or higher

2. **Verify GPU detection**:
   ```bash
   nvidia-smi
   ```

3. **Ollama will automatically use GPU** if available
   - No additional configuration needed
   - You'll see much faster inference times (2-5x speedup)

---

### Running Multiple Models

You can install multiple models for different use cases:

```bash
# Install additional models
ollama pull llama3.2:1b   # Faster, less accurate
ollama pull llama3.2:7b   # Slower, more accurate
ollama pull codellama:7b  # Specialized for code

# List all models
ollama list

# Switch models in config as needed
```

---

### Model Management

```bash
# Remove a model to free space
ollama rm llama3.2:7b

# Update a model to latest version
ollama pull llama3.2:3b

# Show model details
ollama show llama3.2:3b
```

---

## Security Considerations

### Network Exposure
By default, Ollama only listens on localhost (127.0.0.1). If you need to access it from other machines:

```bash
# ⚠️ WARNING: Only do this on trusted networks
export OLLAMA_HOST=0.0.0.0:11434
```

**Security Recommendations**:
- Use firewall rules to restrict access
- Use VPN for remote access
- Do not expose Ollama directly to the internet

### Data Privacy
- All inference happens locally
- No data is sent to external servers
- Model weights are stored locally
- Perfect for sensitive/confidential data

---

## Performance Benchmarks

### Llama 3.2 3B Performance

| Hardware | First Token | Total Time (100 tokens) | Tokens/sec |
|----------|-------------|-------------------------|------------|
| M1 Mac (8 GB) | 1-2s | 8-12s | 8-12 |
| M2 Mac (16 GB) | 0.5-1s | 5-8s | 12-20 |
| Intel i7 (16 GB) | 2-3s | 15-20s | 5-7 |
| Intel i9 (32 GB) | 1-2s | 10-15s | 7-10 |
| NVIDIA RTX 3060 | 0.3-0.5s | 3-5s | 20-30 |
| NVIDIA RTX 4090 | 0.1-0.2s | 1-2s | 50-100 |

---

## Frequently Asked Questions

### Q1: Can I use Ollama for commercial purposes?
**A**: Yes! Ollama is MIT licensed, and Llama 3.2 has a permissive license allowing commercial use.

### Q2: Does Ollama require internet after installation?
**A**: No. Once the model is downloaded, Ollama works completely offline.

### Q3: How much does Ollama cost?
**A**: Ollama is 100% free and open-source. You only pay for the hardware it runs on.

### Q4: Can I use other models besides Llama?
**A**: Yes! Ollama supports many models:
- Llama 2/3 (Meta)
- Mistral (Mistral AI)
- Phi (Microsoft)
- Gemma (Google)
- CodeLlama (Meta)

### Q5: How accurate is Llama 3.2 3B compared to Claude/GPT-4?
**A**:
- **Claude Sonnet 4.5**: State-of-the-art, highest quality
- **GPT-4**: Excellent quality
- **Llama 3.2 3B**: Good quality for most tasks, ~70-80% of GPT-4 performance
- Trade-off: Lower quality for privacy and offline capability

### Q6: Can multiple users query Ollama simultaneously?
**A**: Yes, but performance will degrade. Each concurrent request uses RAM. Consider:
- 1-2 users: No issues with 16 GB RAM
- 3-5 users: Need 32 GB+ RAM
- 5+ users: Consider deploying Ollama on a dedicated server

---

## Resources

- **Official Website**: https://ollama.com
- **GitHub Repository**: https://github.com/ollama/ollama
- **Documentation**: https://github.com/ollama/ollama/blob/main/docs/README.md
- **Model Library**: https://ollama.com/library
- **Discord Community**: https://discord.gg/ollama

---

## Next Steps

After completing Ollama setup:

1. ✅ Verify installation with health check
2. ✅ Pull Llama 3.2 3B model
3. ✅ Run integration tests
4. ⏭️ Update organization deployment settings
5. ⏭️ Test end-to-end with real SOP content
6. ⏭️ Monitor performance and adjust model if needed

---

**Document Version**: 1.0
**Last Updated**: 2025-11-15
**Maintained By**: Engineering Team
