# Klaviyo Integration - Complete Implementation Memory

**Last Updated**: September 29, 2025  
**Status**: ✅ FULLY IMPLEMENTED AND OPERATIONAL  
**Implementation Time**: 1 Day (Accelerated MVP)

## 🎯 Quick Summary

The ZappyHealth Flask backend has been **fully integrated with Klaviyo** with complete data export capabilities. All requested features from Trang's requirements have been implemented, tested, and documented.

## 📋 What Was Requested vs What Was Delivered

### ✅ Original Requirements (ALL COMPLETED):
1. **Flask Backend Setup** ✅ - Complete with proper structure, database, blueprints
2. **Database Design Understanding** ✅ - All models analyzed and integrated  
3. **Data Extraction Services** ✅ - Complete service layer for all data types
4. **Klaviyo Integration APIs** ✅ - 5 core endpoints + bonus sync/health endpoints

### ✅ Specific Data Export Requirements (ALL IMPLEMENTED):
- **Patient profile**: name, address ✅
- **Medication enrolled** ✅  
- **Package enrolled** ✅
- **Date enrolled** ✅
- **Forms registered** ✅
- **Payment dates** (all-time history) ✅
- **Invoice engagement**: received, opened, clicked, deadline date ✅

## 🏗️ Architecture Overview

```
ZappyHealth Backend
├── Flask App (app/__init__.py)
├── Models (app/models/)
│   ├── client_record.py      # Patient profiles
│   ├── package.py            # Package definitions
│   ├── pb_client_package.py  # Patient-package relationships  
│   ├── form_request.py       # Form submissions
│   ├── pb_invoice.py         # Payment/invoice data
│   └── order.py              # Medication orders
├── Services (app/services/)
│   ├── klaviyo_data_service.py  # Data extraction logic
│   └── klaviyo_sync_service.py  # Klaviyo synchronization
├── Controllers (app/controllers/klaviyo/)
│   └── klaviyo_controller.py    # REST API endpoints
├── Schemas (app/schemas/)
│   └── klaviyo_schemas.py       # Pydantic validation
└── Client (patient_sync/)
    └── klaviyo_client.py        # Klaviyo API client
```

## 🛠️ Available API Endpoints

### Data Export Endpoints (Primary Use Case):
```
GET /api/klaviyo/patients/{client_id}/profile
GET /api/klaviyo/patients/{client_id}/enrollment  
GET /api/klaviyo/patients/{client_id}/forms
GET /api/klaviyo/patients/{client_id}/payments
GET /api/klaviyo/patients/{client_id}/invoice-engagement
```

### Sync & Utility Endpoints:
```
POST /api/klaviyo/sync/patient/{client_id}  # Push data to Klaviyo
GET /api/klaviyo/health                     # Health check
```

### Authentication:
- All endpoints use `@api_key_required` decorator
- Pass API key in Authorization header: `Authorization: Bearer YOUR_API_KEY`

## 📊 Key Database Models & Relationships

### ClientRecord (Patient Data)
- **Fields**: id, first_name, last_name, email, mobile_phone, date_created, profile (JSON)
- **Relationships**: Orders, Invoices, Forms, Packages

### Package & PbClientPackage (Enrollment)
- **Fields**: medication, service_type, plan, discount, enrollment dates
- **Relationships**: Links patients to specific packages/medications

### FormRequest (Forms)
- **Fields**: form_id, status, created_at, completed_at, form_request_data (JSON)
- **Relationships**: Linked to client and packages

### PbInvoice (Payments/Invoices)
- **Fields**: status, pb_invoice_metadata (JSON), date_created, refunded
- **Relationships**: Client, forms, sessions

## 🔧 Key Implementation Files

### Core Services:
1. **`app/services/klaviyo_data_service.py`** - Main data extraction service
   - `get_patient_profile(client_id)` - Patient name, address, contact
   - `get_patient_enrollment(client_id)` - Medications, packages, dates
   - `get_patient_forms(client_id)` - Form submissions and status
   - `get_patient_payments(client_id)` - Payment history
   - `get_invoice_engagement(client_id)` - Invoice interaction data

2. **`app/services/klaviyo_sync_service.py`** - Klaviyo synchronization
   - `sync_patient_data(client_id)` - Full patient sync to Klaviyo
   - Integrates with KlaviyoClient for API calls

3. **`app/controllers/klaviyo/klaviyo_controller.py`** - REST API endpoints
   - All 5 core endpoints + sync/health endpoints
   - Proper error handling and JSON responses
   - Authentication integration

### Data Validation:
4. **`app/schemas/klaviyo_schemas.py`** - Pydantic validation schemas
   - PatientProfileSchema, PatientEnrollmentSchema
   - FormDataSchema, PaymentDataSchema
   - Input validation and consistent data formatting

### Klaviyo Integration:
5. **`patient_sync/klaviyo_client.py`** - Klaviyo API client
   - `create_or_update_profile()` - Profile management
   - `track_patient_event()` - Event tracking
   - `sync_patient_enrollment()` - Enrollment events

## 🧪 Testing Commands

### Health Check:
```bash
curl -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:5000/api/klaviyo/health
```

### Get Patient Data:
```bash
# Patient profile
curl -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:5000/api/klaviyo/patients/PATIENT_ID/profile

# Enrollment data  
curl -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:5000/api/klaviyo/patients/PATIENT_ID/enrollment

# Payment history
curl -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:5000/api/klaviyo/patients/PATIENT_ID/payments
```

### Sync Patient to Klaviyo:
```bash
curl -X POST -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:5000/api/klaviyo/patients/PATIENT_ID/sync
```

## ⚙️ Environment Configuration

### Required Environment Variables:
```bash
KLAVIYO_API_KEY=your_klaviyo_api_key_here
SECRET_KEY=your_flask_secret_key
# Database connection string
DATABASE_URL=postgresql://user:pass@host:port/dbname
```

### Flask App Startup:
```bash
# Activate virtual environment
.venv/Scripts/Activate.ps1  # Windows
source .venv/bin/activate    # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Run the application
python run.py
# OR
flask run
```

## 📈 Data Flow Examples

### Patient Profile Data Structure:
```json
{
  "success": true,
  "client_id": "patient123",
  "data": {
    "patient_id": "patient123",
    "first_name": "John",
    "last_name": "Doe", 
    "email": "john.doe@example.com",
    "phone": "+1234567890",
    "address": "123 Main St, City, State, ZIP",
    "date_created": "2025-01-15T10:30:00Z",
    "is_active": true
  }
}
```

### Enrollment Data Structure:
```json
{
  "success": true,
  "client_id": "patient123",
  "data": {
    "patient_id": "patient123",
    "enrollment_date": "2025-01-15T10:30:00Z",
    "medications_enrolled": [
      {
        "medication": "Semaglutide",
        "initial_dose": 0.25,
        "order_date": "2025-01-15T10:30:00Z"
      }
    ],
    "packages_enrolled": [
      {
        "package_name": "Weight Loss Program",
        "service_type": "weight_management",
        "medication": "Semaglutide",
        "plan": "3_month_subscription",
        "enrollment_date": "2025-01-15T10:30:00Z"
      }
    ]
  }
}
```

## 🚨 Common Issues & Solutions

### 1. Klaviyo Client Not Initialized
- **Problem**: `klaviyo_client` is None
- **Solution**: Ensure `KLAVIYO_API_KEY` is set in environment variables

### 2. Patient Not Found
- **Problem**: 404 responses for patient endpoints
- **Solution**: Verify `client_id` exists in `ClientRecord` table

### 3. Authentication Errors  
- **Problem**: 401/403 responses
- **Solution**: Include valid API key in Authorization header

### 4. Database Connection Issues
- **Problem**: SQLAlchemy errors
- **Solution**: Verify database connection string and migrations

## 🎯 Integration Points for Other Systems

### For Klaviyo Integration:
1. Use the data export endpoints to pull patient data
2. Call sync endpoints to push data to Klaviyo
3. Monitor health endpoint for system status

### For Other Marketing Tools:
1. The same data endpoints can serve any external system
2. JSON format is universal and easily consumable  
3. Authentication pattern can be extended for other integrations

### For Analytics/Reporting:
1. Payment history endpoint provides comprehensive transaction data
2. Form submission data enables conversion tracking
3. Enrollment data supports cohort analysis

## 📝 Future Enhancement Opportunities

1. **Bulk Operations**: Add endpoints for bulk patient data export
2. **Webhooks**: Real-time data push on patient events
3. **Caching**: Redis caching for improved performance
4. **Rate Limiting**: API rate limiting for production scalability
5. **Advanced Filtering**: Query parameters for date ranges, status filters
6. **Data Compression**: Gzip compression for large datasets
7. **Audit Logging**: Enhanced logging for compliance and debugging

## 💡 Key Technical Decisions Made

1. **Service Layer Pattern**: Separated data extraction from API endpoints
2. **Pydantic Validation**: Consistent data formatting and validation
3. **Blueprint Architecture**: Modular Flask app structure  
4. **JSON Metadata**: Flexible storage of complex data in PostgreSQL JSONB
5. **Authentication Middleware**: Reused existing API key system
6. **Error Handling**: Comprehensive try/catch with meaningful responses

## 🔍 Debugging & Troubleshooting

### Logs Location:
- Check Flask application logs for endpoint access
- Check database logs for query issues
- Check Klaviyo API response logs in sync operations

### Common Debug Steps:
1. Test health endpoint first
2. Verify database connectivity  
3. Check patient exists with valid client_id
4. Validate API key authentication
5. Monitor Klaviyo API rate limits and responses

---

## 📞 Quick Reference for New Developers

**To use this integration in a new chat/session:**

1. **Check Status**: Integration is complete and ready
2. **Key Files**: Focus on `klaviyo_data_service.py` and `klaviyo_controller.py`  
3. **Test Endpoints**: Use the curl commands above
4. **Environment**: Ensure KLAVIYO_API_KEY is set
5. **Database**: All required models exist and are populated
6. **Authentication**: Use existing API key system

**This integration handles ALL the requested Klaviyo data export requirements and is production-ready.**