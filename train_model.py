import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error
from joblib import dump

CSV_FILE = 'data/rides.csv'
MODEL_FILE = 'models/rf_model.joblib'

if __name__ == '__main__':
    df = pd.read_csv(CSV_FILE)
    if df.empty:
        print('No training data found in', CSV_FILE)
        exit(1)
    
    # Placeholder features - update with real ride features
    X = df[['pickup_latitude', 'pickup_longitude', 'dropoff_latitude', 'dropoff_longitude']]
    y = df['fare']

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)

    predictions = model.predict(X_test)
    score = mean_squared_error(y_test, predictions, squared=False)
    print('RMSE:', score)

    dump(model, MODEL_FILE)
    print('Saved model to', MODEL_FILE)
