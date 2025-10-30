import pyodbc
import os
from dotenv import load_dotenv
from flask import Blueprint, render_template

# Inisialisasi Blueprint
routes = Blueprint('routes', __name__)

# function to create a connection to the database
def create_connection():
    # load the environment variables
    load_dotenv()
    
    # get the connection string
    server = os.getenv('DB_SERVER')
    database = os.getenv('DB_NAME')
    
    # create the connection string
    connection_string = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={server};DATABASE={database};Trusted_Connection=yes'
    
    # try to connect to the database
    try:
        # create the connection
        conn = pyodbc.connect(connection_string)
        return conn
    except pyodbc.Error as e:
        # print the error if there is one
        print(f'Error: {e}')
        return None
