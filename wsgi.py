from app import app, init_database

# Ensure the database exists before the workers start taking requests
init_database()

if __name__ == "__main__":
    app.run()
