import urllib.request
import urllib.error
from django.shortcuts import render
from django.core.cache import cache
import json
from datetime import datetime

def kelvin_to_celsius(kelvin):
    """Convert Kelvin to Celsius"""
    return round(kelvin - 273.15, 1)

def kelvin_to_fahrenheit(kelvin):
    """Convert Kelvin to Fahrenheit"""
    return round((kelvin - 273.15) * 9/5 + 32, 1)

def get_wind_direction(degree):
    """Convert wind degree to direction"""
    directions = ['N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE',
                  'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW']
    index = round(degree / 22.5) % 16
    return directions[index]

def get_weather_background(weather_main):
    """Get gradient based on weather condition"""
    weather_gradients = {
        'Clear': 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
        'Clouds': 'linear-gradient(135deg, #757F9A 0%, #D7DDE8 100%)',
        'Rain': 'linear-gradient(135deg, #4B79A1 0%, #283E51 100%)',
        'Drizzle': 'linear-gradient(135deg, #89F7FE 0%, #66A6FF 100%)',
        'Thunderstorm': 'linear-gradient(135deg, #2C3E50 0%, #4CA1AF 100%)',
        'Snow': 'linear-gradient(135deg, #E6DADA 0%, #274046 100%)',
        'Mist': 'linear-gradient(135deg, #606c88 0%, #3f4c6b 100%)',
        'Fog': 'linear-gradient(135deg, #606c88 0%, #3f4c6b 100%)',
        'Haze': 'linear-gradient(135deg, #F3904F 0%, #3B4371 100%)',
    }
    return weather_gradients.get(weather_main, 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)')

def index(request):
    if request.method == 'POST':
        city = request.POST.get('city', '').strip()

        if not city:
            return render(request, 'index.html', {
                'error': 'Please enter a city name'
            })

        # Check cache first
        cache_key = f'weather_{city.lower()}'
        cached_data = cache.get(cache_key)

        if cached_data:
            return render(request, 'index.html', cached_data)

        try:
            # Fetch current weather data
            api_key = 'a06826bfff1b43fccd1cb059f5df4455'
            url = f'http://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}'

            res = urllib.request.urlopen(url, timeout=10).read()
            json_data = json.loads(res.decode('utf-8'))

            # Extract comprehensive weather data
            temp_kelvin = json_data['main']['temp']
            feels_like_kelvin = json_data['main']['feels_like']
            temp_min_kelvin = json_data['main']['temp_min']
            temp_max_kelvin = json_data['main']['temp_max']

            # Get sunrise and sunset times
            sunrise_timestamp = json_data['sys']['sunrise']
            sunset_timestamp = json_data['sys']['sunset']
            timezone_offset = json_data['timezone']

            sunrise_time = datetime.fromtimestamp(sunrise_timestamp + timezone_offset).strftime('%I:%M %p')
            sunset_time = datetime.fromtimestamp(sunset_timestamp + timezone_offset).strftime('%I:%M %p')

            # Calculate wind speed in different units
            wind_speed_ms = json_data['wind']['speed']
            wind_speed_kmh = round(wind_speed_ms * 3.6, 1)
            wind_speed_mph = round(wind_speed_ms * 2.237, 1)

            # Get wind direction
            wind_deg = json_data['wind'].get('deg', 0)
            wind_direction = get_wind_direction(wind_deg)

            # Get weather description and icon
            weather_main = json_data['weather'][0]['main']
            weather_description = json_data['weather'][0]['description'].title()
            weather_icon = json_data['weather'][0]['icon']

            # Visibility in km
            visibility_m = json_data.get('visibility', 0)
            visibility_km = round(visibility_m / 1000, 1)

            # Cloud coverage
            cloudiness = json_data['clouds']['all']

            data = {
                'city': city.title(),
                'country_code': json_data['sys']['country'],
                'coordinate_lat': json_data['coord']['lat'],
                'coordinate_lon': json_data['coord']['lon'],

                # Temperature data
                'temp_celsius': kelvin_to_celsius(temp_kelvin),
                'temp_fahrenheit': kelvin_to_fahrenheit(temp_kelvin),
                'feels_like_celsius': kelvin_to_celsius(feels_like_kelvin),
                'feels_like_fahrenheit': kelvin_to_fahrenheit(feels_like_kelvin),
                'temp_min_celsius': kelvin_to_celsius(temp_min_kelvin),
                'temp_max_celsius': kelvin_to_celsius(temp_max_kelvin),

                # Weather condition
                'weather_main': weather_main,
                'weather_description': weather_description,
                'weather_icon': weather_icon,
                'weather_gradient': get_weather_background(weather_main),

                # Atmospheric data
                'pressure': json_data['main']['pressure'],
                'humidity': json_data['main']['humidity'],
                'sea_level': json_data['main'].get('sea_level', 'N/A'),
                'grnd_level': json_data['main'].get('grnd_level', 'N/A'),

                # Wind data
                'wind_speed_ms': wind_speed_ms,
                'wind_speed_kmh': wind_speed_kmh,
                'wind_speed_mph': wind_speed_mph,
                'wind_deg': wind_deg,
                'wind_direction': wind_direction,
                'wind_gust': round(json_data['wind'].get('gust', 0) * 3.6, 1),

                # Visibility and clouds
                'visibility_km': visibility_km,
                'visibility_miles': round(visibility_km * 0.621371, 1),
                'cloudiness': cloudiness,

                # Sun times
                'sunrise': sunrise_time,
                'sunset': sunset_time,

                # Additional info
                'timezone': timezone_offset,
                'timestamp': datetime.now().strftime('%B %d, %Y at %I:%M %p'),
            }

            context = {'data': data}

            # Cache for 10 minutes
            cache.set(cache_key, context, 600)

            return render(request, 'index.html', context)

        except urllib.error.HTTPError as e:
            if e.code == 404:
                error_message = f'City "{city}" not found. Please check the spelling and try again.'
            else:
                error_message = f'Error fetching weather data: {e.code}'
            return render(request, 'index.html', {'error': error_message})

        except urllib.error.URLError:
            return render(request, 'index.html', {
                'error': 'Network error. Please check your internet connection.'
            })

        except json.JSONDecodeError:
            return render(request, 'index.html', {
                'error': 'Error processing weather data. Please try again.'
            })

        except Exception as e:
            return render(request, 'index.html', {
                'error': f'An unexpected error occurred: {str(e)}'
            })

    return render(request, 'index.html')