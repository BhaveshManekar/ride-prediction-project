# This file serves as an architecture guide for our MongoDB collections.
# Since MongoDB is schematic-free (NoSQL), we do not need SQLAlchemy model definitions here.

"""
Collections managed in 'ride_prediction_db':

1. users
   - username (String)
   - password (String)

2. forecast_logs
   - username (String)
   - timestamp (Datetime)
   - zone_id (Int)
   - hour (Int)
   - day_of_week (Int)
   - weather_condition (String)
   - predicted_demand (Float)
   - simulated_surge (Float)

3. driver_allocations
   - zone_id (Int)
   - drivers_count (Int)
   - timestamp (Datetime)
"""