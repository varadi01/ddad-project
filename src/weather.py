import openmeteo_requests
import pandas as pd
import requests_cache
from retry_requests import retry
from src.dataaccess.repository import insert_weather, get_sqlite_session, get_site_data
from src.dataaccess.enumeration import SiteCols
from src.file_service import CACHE_DIR

cache_session = requests_cache.CachedSession(str(CACHE_DIR / "weather_cache"), expire_after = -1)
retry_session = retry(cache_session, retries = 5, backoff_factor = 0.2)
openmeteo = openmeteo_requests.Client(session = retry_session)

url = "https://archive-api.open-meteo.com/v1/archive"

def get_and_save_weather():
    session = get_sqlite_session()
    site_df = get_site_data(session)
    
    for _, row in site_df.iterrows():
        site_id = row[SiteCols.ID.value]
        latitude = row[SiteCols.LAT.value]
        longitude = row[SiteCols.LON.value]
        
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
            insert_weather(session, (site_id, date_str, float(daily_row["precipitation_sum"]), float(daily_row["wind_speed_10m_max"])))
