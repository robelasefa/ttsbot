from pymongo import MongoClient
from components import config


mongoclient = MongoClient(config.MONGODB_CONN_STRING)