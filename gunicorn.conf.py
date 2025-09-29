import multiprocessing
import os

loglevel = 'debug'
accesslog = '/var/www/apps/zappy-backend/shared/logs/zappy_backend_access.log'
errorlog = '/var/www/apps/zappy-backend/shared/logs/zappy_backend_error.log'
capture_output = True
enable_stdio_inheritance = True

bind = '0.0.0.0:5000'
workers = 2
