import os

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv(override=True)

mongo_uri = os.getenv("MONGO_URI")
db_name = os.getenv("MONGO_DATABASE")
client = MongoClient(mongo_uri)
mongodb = client[db_name]