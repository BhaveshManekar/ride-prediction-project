"""Initialize MongoDB for the SmartRide app.

This script creates the required MongoDB collections, indexes the user
collection, and ensures the default admin account exists with a hashed
password and fleet-manager access.

Usage:
    python init_mongodb.py
"""
from datetime import datetime
import os

from pymongo import MongoClient, errors
from werkzeug.security import generate_password_hash

MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('MONGO_DB', 'ride_forecast_db')


def is_hashed(pw: str) -> bool:
    return isinstance(pw, str) and (':' in pw or pw.startswith('$'))


def main():
    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        client.server_info()
    except Exception as exc:
        print('Could not connect to MongoDB:', exc)
        print('Make sure MongoDB is running and MONGO_URI is correct.')
        return

    db = client[DB_NAME]

    try:
        db.users.create_index('username', unique=True)
        db.users.create_index('email', unique=True, sparse=True)
    except errors.OperationFailure:
        pass

    admin = db.users.find_one({'username': 'admin'})
    default_pw = os.environ.get('DEFAULT_ADMIN_PASSWORD', 'admin123')

    if not admin:
        db.users.insert_one({
            'username': 'admin',
            'password': generate_password_hash(default_pw),
            'is_admin': True,
            'created_at': datetime.utcnow()
        })
        print("Created default admin user.")
    else:
        updates = {}
        if admin.get('password') == 'admin123' or not is_hashed(admin.get('password', '')):
            updates['password'] = generate_password_hash(default_pw)
        if not admin.get('is_admin'):
            updates['is_admin'] = True
        if updates:
            db.users.update_one({'_id': admin['_id']}, {'$set': updates})
            print("Updated admin user settings.")
        else:
            print("Admin user already exists with secure settings.")

    if 'forecast_logs' not in db.list_collection_names():
        db.forecast_logs.insert_one({'_init': True, 'timestamp': datetime.utcnow()})
        db.forecast_logs.delete_many({'_init': True})
        print("Created forecast_logs collection.")

    if 'driver_allocations' not in db.list_collection_names():
        db.driver_allocations.insert_one({'_init': True, 'timestamp': datetime.utcnow()})
        db.driver_allocations.delete_many({'_init': True})
        print("Created driver_allocations collection.")

    collections = db.list_collection_names()
    print('\nDatabase:', DB_NAME)
    print('Collections:', collections)
    for name in ['users', 'forecast_logs', 'driver_allocations']:
        count = db[name].count_documents({}) if name in collections else 0
        print(f" - {name}: {count} documents")

    client.close()


if __name__ == '__main__':
    main()
