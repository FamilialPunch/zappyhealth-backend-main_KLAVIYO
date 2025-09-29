"""
Klaviyo Integration Schemas

Pydantic schemas for data validation and consistent formatting
of Klaviyo integration data structures.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, validator


class PatientProfileSchema(BaseModel):
    """Schema for patient profile data."""
    patient_id: str = Field(..., description="Unique patient identifier")
    first_name: Optional[str] = Field(None, description="Patient first name")
    last_name: Optional[str] = Field(None, description="Patient last name")
    email: Optional[str] = Field(None, description="Patient email address")
    phone: Optional[str] = Field(None, description="Patient phone number")
    date_created: Optional[str] = Field(None, description="Account creation date (ISO format)")
    time_zone: Optional[str] = Field(None, description="Patient time zone")
    user_email: Optional[str] = Field(None, description="Associated user email")
    is_active: bool = Field(False, description="Account active status")
    is_child_record: bool = Field(False, description="Child record flag")
    cancel_tag: bool = Field(False, description="Cancellation flag")
    address: Optional[str] = Field(None, description="Patient address")
    additional_info: Optional[Dict[str, Any]] = Field(None, description="Additional profile data")

    @validator('email')
    def validate_email(cls, v):
        if v and '@' not in v:
            raise ValueError('Invalid email format')
        return v


class MedicationEnrollmentSchema(BaseModel):
    """Schema for medication enrollment data."""
    medication: Optional[str] = Field(None, description="Medication name")
    initial_dose: Optional[float] = Field(None, description="Initial dosage")
    vial_size: Optional[float] = Field(None, description="Vial size")
    order_date: Optional[str] = Field(None, description="Order date (ISO format)")


class PackageEnrollmentSchema(BaseModel):
    """Schema for package enrollment data."""
    package_name: Optional[str] = Field(None, description="Package name")
    service_type: Optional[str] = Field(None, description="Service type")
    medication: Optional[str] = Field(None, description="Package medication")
    plan: Optional[str] = Field(None, description="Payment plan")
    discount: Optional[str] = Field(None, description="Discount type")
    enrollment_date: Optional[str] = Field(None, description="Enrollment date (ISO format)")
    is_subscription: bool = Field(False, description="Subscription flag")
    is_ongoing: bool = Field(False, description="Ongoing package flag")


class PatientEnrollmentSchema(BaseModel):
    """Schema for patient enrollment data."""
    patient_id: str = Field(..., description="Patient identifier")
    enrollment_date: Optional[str] = Field(None, description="Enrollment date (ISO format)")
    medications_enrolled: List[MedicationEnrollmentSchema] = Field([], description="Enrolled medications")
    packages_enrolled: List[PackageEnrollmentSchema] = Field([], description="Enrolled packages")
    first_order_date: Optional[str] = Field(None, description="First order date (ISO format)")


class FormDataSchema(BaseModel):
    """Schema for form submission data."""
    form_id: str = Field(..., description="Form identifier")
    form_request_id: Optional[str] = Field(None, description="Form request ID")
    status: Optional[str] = Field(None, description="Form status")
    created_at: Optional[str] = Field(None, description="Creation date (ISO format)")
    completed_at: Optional[str] = Field(None, description="Completion date (ISO format)")
    submitted: bool = Field(False, description="Submission status")
    form_type: Optional[str] = Field(None, description="Form type")
    pharmacy: Optional[str] = Field(None, description="Associated pharmacy")
    medication: Optional[str] = Field(None, description="Associated medication")
    form_data: Optional[Dict[str, Any]] = Field(None, description="Form submission data")


class PaymentDataSchema(BaseModel):
    """Schema for payment/invoice data."""
    invoice_id: str = Field(..., description="Invoice identifier")
    pb_invoice_id: Optional[str] = Field(None, description="Practice Better invoice ID")
    status: Optional[str] = Field(None, description="Payment status")
    amount: Optional[float] = Field(None, description="Payment amount")
    payment_date: Optional[str] = Field(None, description="Payment date (ISO format)")
    date_modified: Optional[str] = Field(None, description="Modification date (ISO format)")
    refunded: bool = Field(False, description="Refund status")
    refunded_amount: float = Field(0.0, description="Refunded amount")
    system_generated: bool = Field(False, description="System generated flag")
    invoice_number: Optional[str] = Field(None, description="Invoice number")
    ic_status: bool = Field(False, description="IC status")
    vf_status: bool = Field(False, description="VF status")
    invoice_metadata: Optional[Dict[str, Any]] = Field(None, description="Invoice metadata")
    reminder_data: Optional[Dict[str, Any]] = Field(None, description="Reminder metadata")

    @validator('amount')
    def validate_amount(cls, v):
        if v is not None and v < 0:
            raise ValueError('Amount cannot be negative')
        return v


class InvoiceEngagementSchema(BaseModel):
    """Schema for invoice engagement data."""
    invoice_id: str = Field(..., description="Invoice identifier")
    pb_invoice_id: Optional[str] = Field(None, description="Practice Better invoice ID")
    invoice_received_date: Optional[str] = Field(None, description="Invoice received date (ISO format)")
    status: Optional[str] = Field(None, description="Invoice status")
    deadline_date: Optional[str] = Field(None, description="Payment deadline (ISO format)")
    engagement_status: str = Field("pending", description="Engagement status")
    reminder_sent: bool = Field(False, description="Reminder sent flag")
    sent_date: Optional[str] = Field(None, description="Sent date (ISO format)")
    delivered_date: Optional[str] = Field(None, description="Delivered date (ISO format)")
    opened_date: Optional[str] = Field(None, description="Opened date (ISO format)")
    clicked_date: Optional[str] = Field(None, description="Clicked date (ISO format)")


class ComprehensivePatientDataSchema(BaseModel):
    """Schema for comprehensive patient data."""
    profile: Optional[PatientProfileSchema] = Field(None, description="Patient profile")
    enrollment: Optional[PatientEnrollmentSchema] = Field(None, description="Enrollment data")
    forms: List[FormDataSchema] = Field([], description="Form submissions")
    payments: List[PaymentDataSchema] = Field([], description="Payment history")
    invoice_engagement: List[InvoiceEngagementSchema] = Field([], description="Invoice engagement")
    sync_timestamp: str = Field(..., description="Sync timestamp (ISO format)")


class SyncResultSchema(BaseModel):
    """Schema for sync operation results."""
    success: bool = Field(..., description="Sync success status")
    client_id: str = Field(..., description="Client identifier")
    sync_timestamp: str = Field(..., description="Sync timestamp (ISO format)")
    error: Optional[str] = Field(None, description="Error message if failed")
    profile_sync: Optional[Dict[str, Any]] = Field(None, description="Profile sync result")
    enrollment_sync: Optional[Dict[str, Any]] = Field(None, description="Enrollment sync result")
    payment_syncs: Optional[List[Dict[str, Any]]] = Field(None, description="Payment sync results")
    form_syncs: Optional[List[Dict[str, Any]]] = Field(None, description="Form sync results")


class BulkSyncRequestSchema(BaseModel):
    """Schema for bulk sync requests."""
    patient_ids: List[str] = Field(..., description="List of patient IDs to sync")

    @validator('patient_ids')
    def validate_patient_ids(cls, v):
        if not v:
            raise ValueError('At least one patient ID required')
        if len(v) > 100:
            raise ValueError('Maximum 100 patients per bulk sync')
        return v


class BulkSyncResultSchema(BaseModel):
    """Schema for bulk sync results."""
    success_count: int = Field(..., description="Number of successful syncs")
    failure_count: int = Field(..., description="Number of failed syncs")
    results: List[SyncResultSchema] = Field(..., description="Individual sync results")
    start_time: str = Field(..., description="Bulk sync start time (ISO format)")
    end_time: str = Field(..., description="Bulk sync end time (ISO format)")


class PaginationSchema(BaseModel):
    """Schema for pagination data."""
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Records per page")
    total: int = Field(..., description="Total record count")
    pages: int = Field(..., description="Total pages")
    has_next: bool = Field(..., description="Has next page")
    has_prev: bool = Field(..., description="Has previous page")


class PatientListItemSchema(BaseModel):
    """Schema for patient list items."""
    patient_id: str = Field(..., description="Patient identifier")
    first_name: Optional[str] = Field(None, description="Patient first name")
    last_name: Optional[str] = Field(None, description="Patient last name")
    email: Optional[str] = Field(None, description="Patient email")
    date_created: Optional[str] = Field(None, description="Account creation date (ISO format)")
    is_active: bool = Field(False, description="Account active status")


class PatientListResponseSchema(BaseModel):
    """Schema for patient list responses."""
    success: bool = Field(..., description="Request success status")
    data: List[PatientListItemSchema] = Field(..., description="Patient list")
    pagination: PaginationSchema = Field(..., description="Pagination info")


class HealthCheckSchema(BaseModel):
    """Schema for health check responses."""
    success: bool = Field(..., description="Health check success")
    status: str = Field(..., description="Overall health status")
    health: Dict[str, Any] = Field(..., description="Detailed health info")


class ErrorResponseSchema(BaseModel):
    """Schema for error responses."""
    error: str = Field(..., description="Error message")
    message: Optional[str] = Field(None, description="Detailed error message")
    client_id: Optional[str] = Field(None, description="Associated client ID")


class SuccessResponseSchema(BaseModel):
    """Schema for success responses."""
    success: bool = Field(True, description="Success status")
    message: Optional[str] = Field(None, description="Success message")
    data: Optional[Dict[str, Any]] = Field(None, description="Response data")


# Export validation schemas
class KlaviyoValidationSchemas:
    """Collection of validation schemas for Klaviyo integration."""
    
    PatientProfile = PatientProfileSchema
    PatientEnrollment = PatientEnrollmentSchema
    FormData = FormDataSchema
    PaymentData = PaymentDataSchema
    InvoiceEngagement = InvoiceEngagementSchema
    ComprehensivePatientData = ComprehensivePatientDataSchema
    SyncResult = SyncResultSchema
    BulkSyncRequest = BulkSyncRequestSchema
    BulkSyncResult = BulkSyncResultSchema
    PatientListResponse = PatientListResponseSchema
    HealthCheck = HealthCheckSchema
    ErrorResponse = ErrorResponseSchema
    SuccessResponse = SuccessResponseSchema