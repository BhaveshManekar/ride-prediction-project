from pymongo import MongoClient
from werkzeug.security import check_password_hash

client = MongoClient('mongodb://localhost:27017')
db = client['ride_forecast_db']
user = db.users.find_one({'username': 'admin'})
if not user:
    print('admin user not found')
else:
    print('stored password preview:', user.get('password')[:50])
    ok = check_password_hash(user.get('password'), 'admin123')
    print('password matches default admin123:', ok)
client.close()
