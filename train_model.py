import random
from pathlib import Path
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error
from joblib import dump

CSV_FILE = Path('data') / 'rides.csv'
MODEL_FILE = Path('models') / 'rf_model.joblib'

ZONE_COORDINATES = {
    1: {'lat': 18.5204, 'lng': 73.8567, 'name': 'Pune City Center'},
    2: {'lat': 18.5330, 'lng': 73.8485, 'name': 'Koregaon Park'},
    3: {'lat': 18.6298, 'lng': 73.7997, 'name': 'Balewadi Tech Hub'},
    4: {'lat': 18.4386, 'lng': 73.8678, 'name': 'Kondhwa Residential'},
    5: {'lat': 19.0896, 'lng': 72.8656, 'name': 'Mumbai Central Business District'}
}


def generate_synthetic_rides(num_rides=8000):
    rows = []
    ride_id = 1000
    for zone_id, zone_info in ZONE_COORDINATES.items():
        for day in range(7):
            for hour in range(24):
                for _ in range(5):
                    pickup_lat = zone_info['lat'] + random.uniform(-0.01, 0.01)
                    pickup_lng = zone_info['lng'] + random.uniform(-0.01, 0.01)
                    dropoff_lat = pickup_lat + random.uniform(-0.02, 0.02)
                    dropoff_lng = pickup_lng + random.uniform(-0.02, 0.02)

                    distance = ((pickup_lat - dropoff_lat) ** 2 + (pickup_lng - dropoff_lng) ** 2) ** 0.5 * 111
                    base_fare = 40 + max(distance, 0.2) * 12
                    time_factor = 1.3 if 16 <= hour <= 19 else 1.0
                    day_factor = 1.2 if day in (4, 5, 6) else 1.0
                    zone_factor = 1.0 + (zone_id - 1) * 0.08
                    fare = round(max(base_fare * time_factor * day_factor * zone_factor + random.uniform(-30, 30), 50), 2)

                    ride_datetime = f"2024-01-{day + 1:02d} {hour:02d}:00:00"
                    rows.append({
                        'ride_id': ride_id,
                        'pickup_latitude': round(pickup_lat, 6),
                        'pickup_longitude': round(pickup_lng, 6),
                        'dropoff_latitude': round(dropoff_lat, 6),
                        'dropoff_longitude': round(dropoff_lng, 6),
                        'datetime': ride_datetime,
                        'fare': fare,
                        'hour': hour,
                        'day_of_week': day,
                        'zone': zone_id
                    })
                    ride_id += 1
                    if len(rows) >= num_rides:
                        return pd.DataFrame(rows)
    return pd.DataFrame(rows)


if __name__ == '__main__':
    if not CSV_FILE.exists():
        CSV_FILE.parent.mkdir(parents=True, exist_ok=True)
        print('Generating synthetic training data at', CSV_FILE)
        df = generate_synthetic_rides(8400)
        df.to_csv(CSV_FILE, index=False)
    else:
        df = pd.read_csv(CSV_FILE)
        if df.empty:
            print('Existing rides.csv is empty. Generating synthetic training data.')
            df = generate_synthetic_rides(8400)
            df.to_csv(CSV_FILE, index=False)

    if df.empty:
        print('No training data found in', CSV_FILE)
        exit(1)

    feature_columns = [
        'pickup_latitude',
        'pickup_longitude',
        'dropoff_latitude',
        'dropoff_longitude',
        'hour',
        'day_of_week',
        'zone'
    ]
    X = df[feature_columns]
    y = df['fare']

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    model = RandomForestRegressor(n_estimators=150, random_state=42)
    model.fit(X_train, y_train)

    predictions = model.predict(X_test)
    score = mean_squared_error(y_test, predictions) ** 0.5
    print('RMSE:', score)

    MODEL_FILE.parent.mkdir(parents=True, exist_ok=True)
    dump(model, MODEL_FILE)
    print('Saved model to', MODEL_FILE)
