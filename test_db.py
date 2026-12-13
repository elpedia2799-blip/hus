from sqlalchemy import create_engine, text
from config import Config

engine = create_engine(Config.SQLALCHEMY_DATABASE_URI)

try:
    with engine.connect() as connection:
        result = connection.execute(text("SELECT version()"))
        print("DATABASE CONNECTION SUCCESSFUL!")
        print(result.scalar())

except Exception as error:
    print("DATABASE CONNECTION FAILED:")
    print(error)

finally:
    engine.dispose()