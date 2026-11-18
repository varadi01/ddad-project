from pathlib import Path
import openmeteo_requests
import pandas as pd
import requests_cache
from retry_requests import retry
import sqlite3

OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CACHE_DIR = OUTPUT_DIR / "api_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

cache_session = requests_cache.CachedSession(str(CACHE_DIR / "weather_cache"), expire_after = -1)
retry_session = retry(cache_session, retries = 5, backoff_factor = 0.2)
openmeteo = openmeteo_requests.Client(session = retry_session)

site_df = pd.read_csv("./data/sites.csv")
url = "https://archive-api.open-meteo.com/v1/archive"

db_path = OUTPUT_DIR / "project.sqlite"
connect = sqlite3.connect(db_path)
cursor = connect.cursor()

def setup_database():
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS api_weather (
            SiteID TEXT,
            WeatherDate TEXT,
            PrecipitationMM REAL,
            WindMaxKmh REAL,
            PRIMARY KEY (SiteID, WeatherDate)
        )
    """)
    connect.commit()

def save_into_database(site_id, date, prec, wsmax):
    sql = """INSERT INTO api_weather(SiteID, WeatherDate, PrecipitationMM, WindMaxKmh) VALUES(?,?,?,?)"""
    cursor.execute(sql, (site_id, date, prec, wsmax))
    connect.commit()

def main():
    setup_database()
    
    for _, row in site_df.iterrows():
        site_id = row["SiteID"]
        latitude = row["Latitude"]
        longitude = row["Longitude"]
        
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "start_date": "2026-09-01",
            "end_date": "2026-10-23",
            "daily": ["wind_speed_10m_max", "precipitation_sum"],
            "timezone": "Europe/Budapest",
        }
        responses = openmeteo.weather_api(url, params = params)
        response = responses[0]

        daily = response.Daily()
        daily_wind_speed_10m_max = daily.Variables(0).ValuesAsNumpy()
        daily_precipitation_sum = daily.Variables(1).ValuesAsNumpy()

        daily_data = {
                "date": pd.date_range(
                    start = pd.to_datetime(daily.Time(), unit = "s", utc = True),
                    end =  pd.to_datetime(daily.TimeEnd(), unit = "s", utc = True),
                    freq = pd.Timedelta(seconds = daily.Interval()),
                    inclusive = "left"
                ).tz_convert(response.Timezone().decode())
        }

        daily_data["wind_speed_10m_max"] = daily_wind_speed_10m_max
        daily_data["precipitation_sum"] = daily_precipitation_sum

        daily_dataframe = pd.DataFrame(data = daily_data)
        
        for _, daily_row in daily_dataframe.iterrows():
            date_str = daily_row["date"].strftime('%Y-%m-%d')
            save_into_database(site_id, date_str, float(daily_row["precipitation_sum"]), float(daily_row["wind_speed_10m_max"]))
            

if __name__ == "__main__":
    main()