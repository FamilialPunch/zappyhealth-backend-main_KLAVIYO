# flowerconfig.py
import os
from dotenv import load_dotenv
load_dotenv()

user = os.getenv('FLOWER_USER')
password = os.getenv('FLOWER_PASSWORD')

basic_auth = f"{user}:{password}"
port = 3000
address = 'localhost'
persistent = True
db = 'flower'