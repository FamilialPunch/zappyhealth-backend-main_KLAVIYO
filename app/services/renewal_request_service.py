import os
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from app.models import (
    ClientRecord,
    RenewalRequest
)




def create_auto_renewal_request(client_record):
    pass