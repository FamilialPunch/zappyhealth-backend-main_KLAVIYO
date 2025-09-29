# Klaviyo Data Push - Complete Instruction Manual

**Last Updated**: September 29, 2025  
**Status**: Ready for Production Use  
**Prerequisites**: Klaviyo API Key and List ID configured in `.env`

## 🎯 Overview

This manual explains how to push ZappyHealth patient data directly to Klaviyo using the implemented integration. The system supports both manual API calls and automated synchronization.

## 📋 Table of Contents

1. [Quick Start Guide](#quick-start-guide)
2. [API Endpoints for Data Push](#api-endpoints-for-data-push)
3. [Manual Data Push Methods](#manual-data-push-methods)
4. [Automated Sync Options](#automated-sync-options)
5. [Data Validation & Error Handling](#data-validation--error-handling)
6. [Testing & Troubleshooting](#testing--troubleshooting)
7. [Production Deployment](#production-deployment)

---

## 🚀 Quick Start Guide

### **Step 1: Verify Configuration**
Ensure your `.env` file contains:
```env
KLAVIYO_API_KEY=pk_5cbb7d6934e3d397aea155f945cf7017ca
KLAVIYO_LIST_ID=TB2WcG
SECRET_KEY=your_secret_key_here
```

### **Step 2: Start the Flask Application**
```bash
# Activate virtual environment
.venv/Scripts/Activate.ps1

# Start the server
python run.py
```

### **Step 3: Test Connection**
```bash
curl -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:5000/api/klaviyo/health
```

---

## 🔌 API Endpoints for Data Push

### **Primary Sync Endpoint**
```
POST /api/klaviyo/sync/patient/{client_id}
```
**Purpose**: Push complete patient data to Klaviyo  
**Authentication**: Required (API Key)  
**Response**: JSON with sync results

### **Health Check Endpoint**
```
GET /api/klaviyo/health
```
**Purpose**: Verify Klaviyo integration status  
**Authentication**: Required (API Key)  
**Response**: System health status

---

## 📤 Manual Data Push Methods

### **Method 1: Single Patient Sync (Recommended)**

**API Call:**
```bash
curl -X POST \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  http://localhost:5000/api/klaviyo/sync/patient/PATIENT_ID
```

**Python Example:**
```python
import requests

def sync_patient_to_klaviyo(client_id, api_key):
    """Sync a single patient to Klaviyo"""
    
    url = f"http://localhost:5000/api/klaviyo/sync/patient/{client_id}"
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.post(url, headers=headers)
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Patient {client_id} synced successfully!")
            return result
        else:
            print(f"❌ Sync failed: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

# Usage
result = sync_patient_to_klaviyo("patient123", "your_api_key")
```

### **Method 2: Bulk Patient Sync**

**Python Bulk Sync Script:**
```python
import requests
import time
from typing import List

def bulk_sync_patients_to_klaviyo(patient_ids: List[str], api_key: str, delay: float = 1.0):
    """
    Sync multiple patients to Klaviyo with rate limiting
    
    Args:
        patient_ids: List of patient IDs to sync
        api_key: Your API key for authentication
        delay: Delay between requests (seconds) to respect rate limits
    """
    
    results = []
    
    for i, patient_id in enumerate(patient_ids, 1):
        print(f"Syncing patient {i}/{len(patient_ids)}: {patient_id}")
        
        result = sync_patient_to_klaviyo(patient_id, api_key)
        results.append({
            'patient_id': patient_id,
            'success': result is not None,
            'result': result
        })
        
        # Rate limiting - wait between requests
        if i < len(patient_ids):
            time.sleep(delay)
    
    # Summary
    successful = sum(1 for r in results if r['success'])
    print(f"\n📊 Sync Summary:")
    print(f"✅ Successful: {successful}/{len(patient_ids)}")
    print(f"❌ Failed: {len(patient_ids) - successful}/{len(patient_ids)}")
    
    return results

# Usage Example
patient_list = ["patient123", "patient456", "patient789"]
results = bulk_sync_patients_to_klaviyo(patient_list, "your_api_key")
```

### **Method 3: Database-Driven Sync**

**SQL Query + Python Script:**
```python
import psycopg2
import requests
from datetime import datetime, timedelta

def sync_recent_patients(days_back=7, api_key="your_api_key"):
    """Sync patients created in the last N days"""
    
    # Database connection
    conn = psycopg2.connect("your_database_url")
    cursor = conn.cursor()
    
    # Get recent patients
    cutoff_date = datetime.now() - timedelta(days=days_back)
    query = """
        SELECT id, first_name, last_name, email, date_created
        FROM client_record 
        WHERE date_created >= %s 
        AND is_active = true
        ORDER BY date_created DESC
    """
    
    cursor.execute(query, (cutoff_date,))
    patients = cursor.fetchall()
    
    print(f"Found {len(patients)} recent patients to sync")
    
    # Sync each patient
    for patient in patients:
        patient_id, first_name, last_name, email, date_created = patient
        print(f"Syncing: {first_name} {last_name} ({patient_id})")
        
        result = sync_patient_to_klaviyo(patient_id, api_key)
        
        if result:
            print(f"  ✅ Synced successfully")
        else:
            print(f"  ❌ Sync failed")
        
        time.sleep(0.5)  # Rate limiting
    
    cursor.close()
    conn.close()

# Usage
sync_recent_patients(days_back=30)
```

---

## 🤖 Automated Sync Options

### **Option 1: Webhook-Based Auto-Sync**

**Add to your patient creation/update code:**
```python
def create_patient(patient_data):
    """Create patient and auto-sync to Klaviyo"""
    
    # Create patient in database
    client = ClientRecord(**patient_data)
    db.session.add(client)
    db.session.commit()
    
    # Auto-sync to Klaviyo
    try:
        sync_result = sync_patient_to_klaviyo(client.id, os.getenv('API_KEY'))
        if sync_result:
            print(f"Patient {client.id} auto-synced to Klaviyo")
        else:
            print(f"Auto-sync failed for patient {client.id}")
    except Exception as e:
        print(f"Auto-sync error: {e}")
    
    return client
```

### **Option 2: Scheduled Sync Job**

**Daily Sync Script (schedule with cron/task scheduler):**
```python
#!/usr/bin/env python3
"""
Daily Klaviyo Sync Job
Run this script daily to sync new/updated patients
"""

import os
import sys
from datetime import datetime, timedelta

# Add your app to Python path
sys.path.append('/path/to/your/app')

from app.services.klaviyo_sync_service import KlaviyoSyncService
from app.models.client_record import ClientRecord
from app.database import db

def daily_klaviyo_sync():
    """Sync patients modified in the last 24 hours"""
    
    print(f"Starting daily Klaviyo sync: {datetime.now()}")
    
    # Initialize sync service
    sync_service = KlaviyoSyncService()
    
    # Get patients modified in last 24 hours
    yesterday = datetime.now() - timedelta(days=1)
    
    recent_patients = db.session.query(ClientRecord).filter(
        ClientRecord.record_modified >= yesterday
    ).all()
    
    print(f"Found {len(recent_patients)} patients to sync")
    
    # Sync each patient
    successful = 0
    failed = 0
    
    for patient in recent_patients:
        try:
            result = sync_service.sync_patient_data(patient.id)
            if result.get('success'):
                successful += 1
                print(f"✅ Synced: {patient.first_name} {patient.last_name}")
            else:
                failed += 1
                print(f"❌ Failed: {patient.first_name} {patient.last_name}")
        except Exception as e:
            failed += 1
            print(f"❌ Error syncing {patient.id}: {e}")
    
    print(f"Sync complete: {successful} successful, {failed} failed")

if __name__ == "__main__":
    daily_klaviyo_sync()
```

**Cron Job Setup (Linux/Mac):**
```bash
# Add to crontab (crontab -e)
0 2 * * * /path/to/python /path/to/daily_sync.py >> /var/log/klaviyo_sync.log 2>&1
```

**Windows Task Scheduler:**
```batch
# Create batch file: klaviyo_sync.bat
@echo off
cd /d "C:\Github Repo\zappyhealth-backend-main_KLAVIYO"
call .venv\Scripts\activate.bat
python daily_sync.py >> logs\klaviyo_sync.log 2>&1
```

### **Option 3: Real-Time Event Sync**

**Flask Event Handler:**
```python
from flask import Flask
from sqlalchemy import event
from app.models.client_record import ClientRecord
from app.services.klaviyo_sync_service import KlaviyoSyncService

# Initialize sync service
sync_service = KlaviyoSyncService()

@event.listens_for(ClientRecord, 'after_insert')
def sync_new_patient(mapper, connection, target):
    """Auto-sync when new patient is created"""
    try:
        # Run sync in background (use Celery in production)
        sync_service.sync_patient_data(target.id)
        print(f"Auto-synced new patient: {target.id}")
    except Exception as e:
        print(f"Auto-sync failed for new patient {target.id}: {e}")

@event.listens_for(ClientRecord, 'after_update')
def sync_updated_patient(mapper, connection, target):
    """Auto-sync when patient data is updated"""
    try:
        sync_service.sync_patient_data(target.id)
        print(f"Auto-synced updated patient: {target.id}")
    except Exception as e:
        print(f"Auto-sync failed for updated patient {target.id}: {e}")
```

---

## ✅ Data Validation & Error Handling

### **Pre-Sync Validation**

**Validate Patient Data Before Sync:**
```python
def validate_patient_for_sync(client_id):
    """Validate patient data before syncing to Klaviyo"""
    
    from app.services.klaviyo_data_service import KlaviyoDataService
    
    data_service = KlaviyoDataService()
    
    # Get patient profile
    profile = data_service.get_patient_profile(client_id)
    
    if not profile:
        return False, "Patient not found"
    
    # Validation checks
    errors = []
    
    if not profile.get('email'):
        errors.append("Email is required for Klaviyo sync")
    
    if not profile.get('first_name') and not profile.get('last_name'):
        errors.append("At least first name or last name is required")
    
    if '@' not in (profile.get('email') or ''):
        errors.append("Invalid email format")
    
    if errors:
        return False, "; ".join(errors)
    
    return True, "Validation passed"

# Usage
is_valid, message = validate_patient_for_sync("patient123")
if is_valid:
    sync_patient_to_klaviyo("patient123", api_key)
else:
    print(f"Validation failed: {message}")
```

### **Error Handling Patterns**

**Robust Sync Function with Retries:**
```python
import time
from typing import Optional

def sync_with_retry(client_id: str, api_key: str, max_retries: int = 3) -> Optional[dict]:
    """Sync patient with automatic retries on failure"""
    
    for attempt in range(max_retries):
        try:
            url = f"http://localhost:5000/api/klaviyo/sync/patient/{client_id}"
            headers = {'Authorization': f'Bearer {api_key}'}
            
            response = requests.post(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                print(f"❌ Patient {client_id} not found - skipping")
                return None
            elif response.status_code == 401:
                print(f"❌ Authentication failed - check API key")
                return None
            else:
                print(f"❌ Attempt {attempt + 1} failed: {response.status_code}")
                
        except requests.exceptions.Timeout:
            print(f"❌ Attempt {attempt + 1} timed out")
        except requests.exceptions.ConnectionError:
            print(f"❌ Attempt {attempt + 1} connection error")
        except Exception as e:
            print(f"❌ Attempt {attempt + 1} error: {e}")
        
        # Wait before retry (exponential backoff)
        if attempt < max_retries - 1:
            wait_time = 2 ** attempt  # 1s, 2s, 4s
            print(f"⏳ Retrying in {wait_time} seconds...")
            time.sleep(wait_time)
    
    print(f"❌ All {max_retries} attempts failed for patient {client_id}")
    return None
```

---

## 🧪 Testing & Troubleshooting

### **Test Suite**

**Basic API Tests:**
```python
import requests

def test_klaviyo_integration(api_key, test_patient_id):
    """Complete integration test suite"""
    
    base_url = "http://localhost:5000/api/klaviyo"
    headers = {'Authorization': f'Bearer {api_key}'}
    
    print("🧪 Testing Klaviyo Integration...")
    
    # Test 1: Health Check
    print("\n1. Testing health check...")
    response = requests.get(f"{base_url}/health", headers=headers)
    
    if response.status_code == 200:
        health = response.json()
        print(f"✅ Health check passed: {health.get('status')}")
    else:
        print(f"❌ Health check failed: {response.status_code}")
        return False
    
    # Test 2: Patient Profile
    print("\n2. Testing patient profile retrieval...")
    response = requests.get(f"{base_url}/patients/{test_patient_id}/profile", headers=headers)
    
    if response.status_code == 200:
        profile = response.json()
        print(f"✅ Profile retrieved for: {profile['data'].get('first_name')} {profile['data'].get('last_name')}")
    else:
        print(f"❌ Profile retrieval failed: {response.status_code}")
        return False
    
    # Test 3: Patient Sync
    print("\n3. Testing patient sync...")
    response = requests.post(f"{base_url}/sync/patient/{test_patient_id}", headers=headers)
    
    if response.status_code == 200:
        sync_result = response.json()
        print(f"✅ Sync completed: {sync_result.get('message')}")
    else:
        print(f"❌ Sync failed: {response.status_code}")
        return False
    
    print("\n🎉 All tests passed! Integration is working correctly.")
    return True

# Run tests
test_klaviyo_integration("your_api_key", "test_patient_id")
```

### **Common Issues & Solutions**

| Issue | Symptoms | Solution |
|-------|----------|----------|
| **API Key Invalid** | 401 Unauthorized | Verify `KLAVIYO_API_KEY` in `.env` |
| **Patient Not Found** | 404 Not Found | Check `client_id` exists in database |
| **Rate Limiting** | 429 Too Many Requests | Add delays between requests |
| **Timeout Errors** | Connection timeouts | Increase timeout, check network |
| **Data Validation** | 400 Bad Request | Validate email format and required fields |

### **Debug Mode**

**Enable Detailed Logging:**
```python
import logging

# Configure detailed logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def debug_sync_patient(client_id, api_key):
    """Sync with detailed debug information"""
    
    logger.debug(f"Starting sync for patient: {client_id}")
    
    # Validate data first
    is_valid, message = validate_patient_for_sync(client_id)
    logger.debug(f"Validation result: {is_valid} - {message}")
    
    if not is_valid:
        logger.error(f"Validation failed: {message}")
        return None
    
    # Attempt sync
    logger.debug(f"Making sync request to API...")
    result = sync_patient_to_klaviyo(client_id, api_key)
    
    if result:
        logger.debug(f"Sync successful: {result}")
    else:
        logger.error(f"Sync failed for patient: {client_id}")
    
    return result
```

---

## 🚀 Production Deployment

### **Environment Configuration**

**Production .env Setup:**
```env
# Production Environment Variables
FLASK_ENV=production
FLASK_DEBUG=False

# Klaviyo Configuration
KLAVIYO_API_KEY=pk_live_your_production_api_key
KLAVIYO_LIST_ID=your_production_list_id

# Database
DATABASE_URL=postgresql://prod_user:secure_password@db.company.com:5432/zappyhealth_prod

# Security
SECRET_KEY=your_very_secure_production_secret_key

# Logging
LOG_LEVEL=INFO
```

### **Production Sync Script**

**Scalable Production Sync:**
```python
import os
import logging
import asyncio
import aiohttp
from concurrent.futures import ThreadPoolExecutor
from typing import List

# Production logging
logging.basicConfig(
    level=getattr(logging, os.getenv('LOG_LEVEL', 'INFO')),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ProductionKlaviyoSync:
    """Production-ready Klaviyo sync with concurrency and error handling"""
    
    def __init__(self, api_key: str, max_workers: int = 10):
        self.api_key = api_key
        self.max_workers = max_workers
        self.base_url = os.getenv('KLAVIYO_API_BASE_URL', 'http://localhost:5000/api/klaviyo')
    
    async def sync_patient_async(self, session: aiohttp.ClientSession, client_id: str) -> dict:
        """Async patient sync"""
        
        url = f"{self.base_url}/sync/patient/{client_id}"
        headers = {'Authorization': f'Bearer {self.api_key}'}
        
        try:
            async with session.post(url, headers=headers, timeout=30) as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info(f"✅ Synced patient {client_id}")
                    return {'client_id': client_id, 'success': True, 'result': result}
                else:
                    error_text = await response.text()
                    logger.error(f"❌ Sync failed for {client_id}: {response.status} - {error_text}")
                    return {'client_id': client_id, 'success': False, 'error': error_text}
                    
        except Exception as e:
            logger.error(f"❌ Exception syncing {client_id}: {e}")
            return {'client_id': client_id, 'success': False, 'error': str(e)}
    
    async def bulk_sync_async(self, patient_ids: List[str]) -> List[dict]:
        """Async bulk sync with concurrency control"""
        
        logger.info(f"Starting bulk sync of {len(patient_ids)} patients")
        
        connector = aiohttp.TCPConnector(limit=self.max_workers)
        timeout = aiohttp.ClientTimeout(total=300)  # 5 minute total timeout
        
        async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
            # Create semaphore to limit concurrent requests
            semaphore = asyncio.Semaphore(self.max_workers)
            
            async def limited_sync(client_id):
                async with semaphore:
                    return await self.sync_patient_async(session, client_id)
            
            # Execute all syncs concurrently
            tasks = [limited_sync(client_id) for client_id in patient_ids]
            results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        successful = sum(1 for r in results if isinstance(r, dict) and r.get('success'))
        failed = len(results) - successful
        
        logger.info(f"Bulk sync complete: {successful} successful, {failed} failed")
        return results
    
    def sync_patients(self, patient_ids: List[str]) -> List[dict]:
        """Synchronous wrapper for async bulk sync"""
        return asyncio.run(self.bulk_sync_async(patient_ids))

# Usage in production
def production_sync_job():
    """Production sync job - can be scheduled or triggered"""
    
    api_key = os.getenv('API_KEY')
    sync_service = ProductionKlaviyoSync(api_key, max_workers=20)
    
    # Get patients to sync (from database, file, etc.)
    patient_ids = get_patients_to_sync()  # Your implementation
    
    if patient_ids:
        results = sync_service.sync_patients(patient_ids)
        
        # Log summary
        successful = sum(1 for r in results if r.get('success'))
        logger.info(f"Production sync completed: {successful}/{len(patient_ids)} successful")
        
        return results
    else:
        logger.info("No patients to sync")
        return []
```

### **Monitoring & Alerts**

**Health Monitoring Script:**
```python
import requests
import smtplib
from email.mime.text import MimeText

def monitor_klaviyo_health():
    """Monitor Klaviyo integration health"""
    
    try:
        response = requests.get(
            f"{os.getenv('API_BASE_URL')}/api/klaviyo/health",
            headers={'Authorization': f'Bearer {os.getenv("API_KEY")}'},
            timeout=10
        )
        
        if response.status_code == 200:
            health = response.json()
            if health.get('status') != 'healthy':
                send_alert(f"Klaviyo integration degraded: {health}")
        else:
            send_alert(f"Klaviyo health check failed: {response.status_code}")
            
    except Exception as e:
        send_alert(f"Klaviyo health check error: {e}")

def send_alert(message):
    """Send alert email"""
    # Implementation depends on your email service
    print(f"🚨 ALERT: {message}")
```

---

## 📊 Performance & Best Practices

### **Rate Limiting Guidelines**
- **Klaviyo API Limit**: ~100 requests per minute
- **Recommended**: 1 request per second with bursts up to 5/second
- **Bulk Operations**: Use delays between batches

### **Data Optimization**
- **Profile Updates**: Only sync when data actually changes
- **Batch Processing**: Group operations when possible
- **Caching**: Cache Klaviyo responses to avoid duplicate calls

### **Error Recovery**
- **Exponential Backoff**: Implement retry logic with increasing delays
- **Dead Letter Queue**: Store failed syncs for manual review
- **Monitoring**: Track success rates and alert on degradation

---

## 📞 Support & Maintenance

### **Log Locations**
- **Application Logs**: `logs/klaviyo_sync.log`
- **Flask App Logs**: Standard Flask logging
- **Database Logs**: PostgreSQL logs for data queries

### **Maintenance Tasks**
1. **Weekly**: Review sync success rates and failed operations
2. **Monthly**: Update API keys if needed
3. **Quarterly**: Performance optimization review

### **Emergency Procedures**
1. **API Key Compromised**: Update `.env` and restart services
2. **Sync Failures**: Check health endpoint and Klaviyo API status
3. **Data Issues**: Use debug mode to identify validation problems

---

**🎉 Your Klaviyo integration is now ready for production use with comprehensive data push capabilities!**