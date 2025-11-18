# Pinecone Setup Guide for Online Proprietary Deployment Mode

**Date**: 2025-11-15
**Purpose**: Enable online proprietary RAG mode using Pinecone vector database

---

## Overview

Pinecone is a fully managed vector database optimized for similarity search at scale. It provides high-performance vector storage and retrieval with minimal operational overhead.

**Benefits**:
- ✅ Fully managed (no infrastructure management)
- ✅ High performance at scale
- ✅ Built-in replication and backup
- ✅ Simple API
- ✅ Pay-as-you-go pricing
- ✅ Free tier available (100K vectors, 1 index)

---

## Account Setup

### Step 1: Create Pinecone Account

1. Visit https://www.pinecone.io/
2. Click "Sign Up" or "Start Free"
3. Choose sign-up method:
   - Email/Password
   - Google OAuth
   - GitHub OAuth
4. Verify your email address
5. Complete account setup

### Step 2: Access Dashboard

After signing up:
1. Log in to https://app.pinecone.io/
2. You'll see the Pinecone console dashboard
3. Free tier is automatically activated

---

## Getting Your API Key

### Step 1: Navigate to API Keys

1. Log in to Pinecone console
2. Click on **"API Keys"** in the left sidebar
3. You'll see your default API key

### Step 2: Create New API Key (Recommended)

For production use, create a dedicated API key:

1. Click **"Create API Key"**
2. Enter a descriptive name: `production-knowledge-bot`
3. Click **"Create Key"**
4. **IMPORTANT**: Copy the API key immediately
   - It will only be shown once
   - Store it securely (password manager, secrets vault)

### Step 3: Note Your Environment

Pinecone uses different environments for different regions:
- Check the **"Environment"** field on your dashboard
- Common values: `us-east-1-aws`, `us-west-2-aws`, `eu-west-1-aws`
- You'll need this for configuration

**Example**:
```
API Key: pk-12345abcdef67890ghijklmnop
Environment: us-east-1-aws
```

---

## Configuration

### Step 1: Set Environment Variables

**macOS/Linux**:
```bash
# Add to ~/.bashrc, ~/.zshrc, or ~/.bash_profile
export PINECONE_API_KEY="your-api-key-here"
export PINECONE_ENVIRONMENT="us-east-1-aws"

# Reload shell config
source ~/.bashrc  # or ~/.zshrc
```

**Windows PowerShell**:
```powershell
# Set user-level environment variables
[System.Environment]::SetEnvironmentVariable('PINECONE_API_KEY', 'your-api-key-here', 'User')
[System.Environment]::SetEnvironmentVariable('PINECONE_ENVIRONMENT', 'us-east-1-aws', 'User')

# Reload environment
$env:PINECONE_API_KEY = "your-api-key-here"
$env:PINECONE_ENVIRONMENT = "us-east-1-aws"
```

**Windows Command Prompt**:
```cmd
setx PINECONE_API_KEY "your-api-key-here"
setx PINECONE_ENVIRONMENT "us-east-1-aws"
```

### Step 2: Verify Configuration

```bash
# Check environment variables are set
echo $PINECONE_API_KEY  # macOS/Linux
echo %PINECONE_API_KEY%  # Windows CMD
$env:PINECONE_API_KEY  # Windows PowerShell
```

### Step 3: Update Backend .env File (Optional)

For local development, create/update `backend/.env`:

```bash
# Create .env file
cat > backend/.env << EOF
PINECONE_API_KEY=your-api-key-here
PINECONE_ENVIRONMENT=us-east-1-aws
PINECONE_INDEX_NAME=sop-embeddings
EOF
```

---

## Creating the Index

The application will automatically create the Pinecone index on first use. However, you can also create it manually:

### Option 1: Automatic Creation (Recommended)

The application handles this automatically when you:
1. Create an organization with `rag_provider = "proprietary"`
2. Ingest the first SOP

**Index Configuration** (automatic):
- **Name**: `sop-embeddings`
- **Dimensions**: 384 (matching Sentence-Transformers model)
- **Metric**: cosine
- **Pod Type**: Starter (free tier) or p1.x1 (paid)

### Option 2: Manual Creation via Console

1. Log in to Pinecone console
2. Click **"Create Index"**
3. Configure:
   - **Name**: `sop-embeddings`
   - **Dimensions**: `384`
   - **Metric**: `cosine`
   - **Pod Type**: `Starter` (free) or `p1.x1` (production)
4. Click **"Create Index"**
5. Wait 1-2 minutes for index to be ready

### Option 3: Manual Creation via CLI

```bash
# Install Pinecone client
pip install pinecone-client

# Create index using Python
python << EOF
import pinecone
import os

pinecone.init(
    api_key=os.getenv('PINECONE_API_KEY'),
    environment=os.getenv('PINECONE_ENVIRONMENT')
)

# Create index if it doesn't exist
if 'sop-embeddings' not in pinecone.list_indexes():
    pinecone.create_index(
        name='sop-embeddings',
        dimension=384,
        metric='cosine',
        pod_type='p1.x1'  # or 'starter' for free tier
    )
    print("✅ Index created successfully")
else:
    print("ℹ️ Index already exists")
EOF
```

---

## Testing Pinecone Connection

### Test 1: Basic Connection Test

```bash
cd backend
source venv/bin/activate

python << EOF
import os
from app.services.vector_store import pinecone_vector_store

# Test connection
try:
    stats = pinecone_vector_store.get_stats()
    print("✅ Pinecone connection successful")
    print(f"   Index: {stats.get('index_name', 'unknown')}")
    print(f"   Dimensions: {stats.get('dimension', 'unknown')}")
    print(f"   Total vectors: {stats.get('total_vector_count', 0)}")
except Exception as e:
    print(f"❌ Connection failed: {e}")
EOF
```

**Expected Output**:
```
✅ Pinecone connection successful
   Index: sop-embeddings
   Dimensions: 384
   Total vectors: 0
```

### Test 2: Integration Test with Application

```bash
cd backend
source venv/bin/activate
python test_deployment_modes.py
```

**Expected Output**:
```
================================================================================
TEST 2: Online + Proprietary RAG (Pinecone + Claude)
================================================================================
✅ Created test organization: Test Org - online-proprietary (ID: 2)
Deployment settings: mode=online, provider=proprietary
✅ Created test team: Test Team (ID: 2)
✅ Created test user: test-org2@example.com (ID: 2)
✅ Created test SOP: Proprietary Test SOP - Online Mode (ID: 43)
📤 Ingesting SOP 43 to Pinecone...
INFO:app.services.chunking_service:Created 1 chunks for SOP 43 (avg 76 words/chunk)
INFO:app.services.embeddings_service:Generated 1 embeddings successfully
INFO:app.services.rag_ingestion_service:Generated 1 embeddings (384-dim)
INFO:app.services.vector_store:Uploaded 1 vectors to Pinecone
Ingestion result: {'status': 'success', 'sop_id': 43, 'chunks': 1, 'vectors': 1}
💬 Querying bot about the SOP...
✅ Query response received:
   Answer: According to the troubleshooting section...
   Confidence: high
   Model: claude-sonnet-4.5
   Chunks retrieved: 1

✅ TEST 2 PASSED: Online-Proprietary mode works correctly
```

---

## Integration with Application

### Backend Configuration

The application automatically detects Pinecone credentials from environment variables. Verify in `backend/app/core/config.py`:

```python
# Pinecone Configuration (automatically loaded from environment)
PINECONE_API_KEY: str = Field(default_factory=lambda: os.getenv('PINECONE_API_KEY', ''))
PINECONE_ENVIRONMENT: str = Field(default_factory=lambda: os.getenv('PINECONE_ENVIRONMENT', 'us-east-1-aws'))
PINECONE_INDEX_NAME: str = "sop-embeddings"
```

### Update Organization Settings

To enable online proprietary mode for an organization:

**Option 1: SQL Update**:
```sql
UPDATE organizations
SET
  deployment_mode = 'online',
  rag_provider = 'proprietary',
  vector_store_type = 'pinecone',
  llm_provider = 'claude'
WHERE id = YOUR_ORG_ID;
```

**Option 2: API Update** (once implemented):
```bash
curl -X PUT http://localhost:8000/api/v1/organizations/{org_id}/deployment-settings \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "deployment_mode": "online",
    "rag_provider": "proprietary",
    "vector_store_type": "pinecone",
    "llm_provider": "claude"
  }'
```

---

## Pricing

### Free Tier (Starter)
- **Vectors**: Up to 100,000 vectors
- **Indexes**: 1 index
- **Storage**: ~10 GB (varies by dimensions)
- **Queries**: Unlimited
- **Cost**: $0/month

**Best for**: Testing, small projects, proof of concept

### Production Tiers

#### p1.x1 Pod
- **Storage**: 5 GB per pod
- **Replicas**: 1-10 (for high availability)
- **Cost**: ~$70/month per pod
- **Vectors**: ~1.3 million vectors (384 dimensions)

#### p1.x2 Pod
- **Storage**: 10 GB per pod
- **Cost**: ~$140/month per pod
- **Vectors**: ~2.6 million vectors (384 dimensions)

#### p2.x1 Pod (Performance)
- **Storage**: 5 GB per pod
- **Cost**: ~$100/month per pod
- **Performance**: 2x faster queries than p1

### Estimate Your Costs

**Formula**:
```
Vectors Needed = Total SOPs × Average Chunks per SOP
                = Total SOPs × (Average Word Count / 800)

Storage Needed = Vectors × 384 dimensions × 4 bytes
                ≈ Vectors × 1.5 KB

Example for 1000 SOPs (avg 3000 words each):
  Vectors = 1000 × (3000 / 800) = 3,750 vectors
  Storage = 3,750 × 1.5 KB = 5.6 MB
  Cost = Free tier (well under 100K limit)

Example for 10,000 SOPs:
  Vectors = 10,000 × (3000 / 800) = 37,500 vectors
  Storage = 37,500 × 1.5 KB = 56 MB
  Cost = Free tier (under 100K limit)

Example for 100,000 SOPs:
  Vectors = 100,000 × (3000 / 800) = 375,000 vectors
  Storage = 375,000 × 1.5 KB = 560 MB
  Cost = p1.x1 pod (~$70/month)
```

---

## Troubleshooting

### Issue 1: API Key Not Set

**Symptoms**:
```
ERROR: PINECONE_API_KEY environment variable not set
```

**Solution**:
```bash
# Check if API key is set
echo $PINECONE_API_KEY

# If empty, set it
export PINECONE_API_KEY="your-api-key-here"

# For persistence, add to shell config
echo 'export PINECONE_API_KEY="your-api-key-here"' >> ~/.bashrc
source ~/.bashrc
```

---

### Issue 2: Invalid API Key

**Symptoms**:
```
ERROR: Invalid API key or environment
PineconeException: (401) Unauthorized
```

**Solutions**:
1. Verify API key is correct (no extra spaces)
2. Check you're using the right environment
3. Generate a new API key from Pinecone console
4. Ensure API key has not been deleted

```bash
# Test API key directly
curl https://controller.us-east-1-aws.pinecone.io/actions/whoami \
  -H "Api-Key: $PINECONE_API_KEY"

# Expected output: {"project_name": "...", "user_name": "...", "user_label": "..."}
```

---

### Issue 3: Index Not Found

**Symptoms**:
```
ERROR: Index 'sop-embeddings' not found
```

**Solution**:
```bash
# List all indexes
python << EOF
import pinecone
import os

pinecone.init(
    api_key=os.getenv('PINECONE_API_KEY'),
    environment=os.getenv('PINECONE_ENVIRONMENT')
)

indexes = pinecone.list_indexes()
print(f"Available indexes: {indexes}")

# Create index if missing
if 'sop-embeddings' not in indexes:
    pinecone.create_index(
        name='sop-embeddings',
        dimension=384,
        metric='cosine'
    )
    print("✅ Index created")
EOF
```

---

### Issue 4: Dimension Mismatch

**Symptoms**:
```
ERROR: Vector dimensions (384) don't match index dimensions (1536)
```

**Cause**: Index was created with wrong dimensions

**Solution**:
```bash
# Delete old index and create new one
python << EOF
import pinecone
import os

pinecone.init(
    api_key=os.getenv('PINECONE_API_KEY'),
    environment=os.getenv('PINECONE_ENVIRONMENT')
)

# Delete old index
pinecone.delete_index('sop-embeddings')

# Create with correct dimensions
pinecone.create_index(
    name='sop-embeddings',
    dimension=384,  # IMPORTANT: Must match embedding model
    metric='cosine'
)
print("✅ Index recreated with correct dimensions")
EOF
```

---

### Issue 5: Rate Limiting

**Symptoms**:
```
ERROR: Rate limit exceeded (429)
```

**Cause**: Too many requests in a short time

**Solutions**:
1. **Add retry logic** (already implemented in application)
2. **Batch operations** (already implemented)
3. **Upgrade to paid tier** for higher rate limits

---

### Issue 6: Network Connectivity

**Symptoms**:
```
ERROR: Connection timeout
ERROR: Failed to connect to Pinecone
```

**Solutions**:
1. **Check internet connection**
2. **Verify firewall settings** allow HTTPS to `*.pinecone.io`
3. **Check DNS resolution**:
   ```bash
   nslookup controller.us-east-1-aws.pinecone.io
   ```
4. **Test with curl**:
   ```bash
   curl -I https://controller.us-east-1-aws.pinecone.io
   ```

---

## Security Best Practices

### 1. API Key Management

**❌ Don't**:
- Commit API keys to Git
- Share API keys in Slack/email
- Use production keys in development
- Embed keys in frontend code

**✅ Do**:
- Store in environment variables
- Use secrets management (AWS Secrets Manager, HashiCorp Vault)
- Create separate keys for dev/staging/production
- Rotate keys regularly
- Use `.env` files (with `.gitignore`)

### 2. Network Security

- Use HTTPS only (default with Pinecone)
- Restrict API access by IP if possible
- Monitor API usage for anomalies

### 3. Data Privacy

- Understand data residency (Pinecone stores in AWS regions)
- Use encryption at rest (enabled by default)
- Implement access controls at application level

---

## Monitoring & Maintenance

### Monitor Index Usage

```bash
# Check index stats
python << EOF
import pinecone
import os

pinecone.init(
    api_key=os.getenv('PINECONE_API_KEY'),
    environment=os.getenv('PINECONE_ENVIRONMENT')
)

index = pinecone.Index('sop-embeddings')
stats = index.describe_index_stats()

print(f"Total vectors: {stats['total_vector_count']}")
print(f"Namespaces: {list(stats.get('namespaces', {}).keys())}")
print(f"Dimension: {stats.get('dimension', 'unknown')}")
EOF
```

### Monitor via Dashboard

1. Log in to Pinecone console
2. Select your index
3. View metrics:
   - Total vectors
   - Query latency (p50, p99)
   - Storage usage
   - Request counts

### Set Up Alerts

Pinecone console allows setting up alerts for:
- High error rates
- Approaching storage limits
- Unusual query patterns

---

## Migration Between Environments

### Exporting Data

```bash
# Export vectors from Pinecone
python << EOF
import pinecone
import os
import json

pinecone.init(
    api_key=os.getenv('PINECONE_API_KEY'),
    environment=os.getenv('PINECONE_ENVIRONMENT')
)

index = pinecone.Index('sop-embeddings')

# Fetch all vectors (for small indexes)
results = index.query(
    vector=[0]*384,
    top_k=10000,
    include_values=True,
    include_metadata=True
)

# Save to file
with open('pinecone_backup.json', 'w') as f:
    json.dump(results, f)

print("✅ Backup complete")
EOF
```

### Switching to ChromaDB (Offline Mode)

To migrate from Pinecone to ChromaDB:

1. Update organization settings to offline mode
2. Re-ingest all SOPs (application will automatically use ChromaDB)
3. Verify queries work correctly
4. (Optional) Delete Pinecone index to stop billing

---

## Cost Optimization Tips

1. **Use Free Tier for Development**
   - Keep dev/staging on free tier
   - Only use paid tier for production

2. **Optimize Vector Dimensions**
   - Current: 384 dimensions (good balance)
   - Consider: 128 dimensions for lower storage (trade-off: lower accuracy)

3. **Implement Deduplication**
   - Don't store duplicate chunks
   - Use content hashing to detect duplicates

4. **Clean Up Old Data**
   - Delete vectors for deleted SOPs
   - Archive old/unused SOPs

5. **Monitor Usage**
   - Set up billing alerts
   - Review usage monthly
   - Scale pods based on actual needs

---

## Comparing Pinecone vs ChromaDB

| Feature | Pinecone | ChromaDB (Offline) |
|---------|----------|-------------------|
| **Cost** | $0-$70+/month | Free |
| **Scalability** | Excellent (millions of vectors) | Good (thousands-millions) |
| **Performance** | Excellent (optimized) | Good (depends on hardware) |
| **Maintenance** | None (managed) | Self-managed |
| **Internet Required** | Yes | No |
| **Data Privacy** | Cloud storage | Local storage |
| **Setup Complexity** | Low (API key only) | Medium (local setup) |
| **Best For** | Production, scale, convenience | Development, privacy, offline |

---

## Frequently Asked Questions

### Q1: Can I use Pinecone free tier for production?
**A**: Yes, if you have under 100K vectors. Monitor usage and upgrade when needed.

### Q2: How long does Pinecone store data?
**A**: Indefinitely, until you delete the index or vectors.

### Q3: Can I switch from Pinecone to ChromaDB later?
**A**: Yes! Just update organization settings and re-ingest SOPs.

### Q4: Is Pinecone GDPR compliant?
**A**: Yes. Pinecone is SOC 2 Type II certified and GDPR compliant.

### Q5: Can I use multiple indexes for different organizations?
**A**: Yes, but each index costs separately. Consider using namespaces instead:
```python
# Namespace per organization
index.upsert(vectors, namespace=f"org-{org_id}")
index.query(query_vector, namespace=f"org-{org_id}")
```

### Q6: What happens if I exceed free tier limits?
**A**: You'll need to upgrade to paid tier or delete old vectors.

---

## Resources

- **Pinecone Website**: https://www.pinecone.io/
- **Documentation**: https://docs.pinecone.io/
- **API Reference**: https://docs.pinecone.io/reference/
- **Status Page**: https://status.pinecone.io/
- **Support**: support@pinecone.io
- **Community Slack**: https://www.pinecone.io/community/

---

## Next Steps

After completing Pinecone setup:

1. ✅ Create account and get API key
2. ✅ Set environment variables
3. ✅ Create index (or let app auto-create)
4. ✅ Run integration tests
5. ⏭️ Update organization settings to use proprietary mode
6. ⏭️ Ingest SOPs and test queries
7. ⏭️ Monitor usage and optimize as needed

---

**Document Version**: 1.0
**Last Updated**: 2025-11-15
**Maintained By**: Engineering Team
