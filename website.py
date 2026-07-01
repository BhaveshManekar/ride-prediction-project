from app import create_app

site = create_app()

if __name__ == "__main__":
    print("\n  Ride Forecast Website (MongoDB Integration Active)")
    print("  Open in browser: http://127.0.0.1:5000\n")
    site.run(debug=True, port=5000)