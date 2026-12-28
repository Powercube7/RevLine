import requests
from django.core.cache import cache

OPEN_METEO_URL = 'https://api.open-meteo.com/v1/forecast'
CACHE_SECONDS = 600


def map_weather_code(code):
    if code in (0, 1):
        return 'clear'
    if code in (2, 3, 45, 48):
        return 'cloudy'
    return 'rain'


def describe_weather(condition, temperature, wind_speed=0):
    if condition == 'rain':
        return {
            'label': 'Wet / Rain',
            'tooltip': f'Rain or wet track ({temperature}°C) — reduced grip and aquaplaning risk.',
        }
    if temperature < 12:
        return {
            'label': 'Cold Track',
            'tooltip': f'Low temperature ({temperature}°C) — tires take longer to warm up.',
        }
    if wind_speed >= 30:
        return {
            'label': 'Gusty Wind',
            'tooltip': f'Strong wind ({wind_speed} km/h) — watch out on straights and under braking.',
        }
    if condition == 'cloudy':
        return {
            'label': 'Cloudy / Cool',
            'tooltip': f'Overcast skies ({temperature}°C) — steady track temperature.',
        }
        
    return {
        'label': 'Optimal Dry',
        'tooltip': f'Dry and clear conditions ({temperature}°C) — consistent grip.',
    } 


def parse_current_block(current):
    temperature = round(float(current['temperature_2m']), 1)
    wind_speed = round(float(current['wind_speed_10m']), 1)
    condition = map_weather_code(current['weather_code'])
    summary = describe_weather(condition, temperature, wind_speed)
    return {
        'temperature': temperature,
        'humidity': int(current['relative_humidity_2m']),
        'wind_speed': wind_speed,
        'wind_direction': int(current['wind_direction_10m']),
        'condition': condition,
        'label': summary['label'],
        'tooltip': summary['tooltip'],
    }


def get_weather(circuit):
    key = f'weather:circuit:{circuit.pk}'
    cached = cache.get(key)
    if cached is not None:
        return cached

    params = {
        'latitude': float(circuit.latitude),
        'longitude': float(circuit.longitude),
        'current': 'temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,weather_code',
    }

    try:
        r = requests.get(OPEN_METEO_URL, params=params, timeout=4)
        r.raise_for_status()
        weather = parse_current_block(r.json()['current'])
    except (requests.RequestException, ValueError, KeyError, TypeError):
        return None

    cache.set(key, weather, CACHE_SECONDS)
    return weather


def get_weather_for_circuits(circuits):
    result = {}
    missing = []

    for c in circuits:
        cached = cache.get(f'weather:circuit:{c.pk}')
        if cached is not None:
            result[c.pk] = cached
        else:
            missing.append(c)

    if not missing:
        return result

    params = {
        'latitude': ','.join(str(float(c.latitude)) for c in missing),
        'longitude': ','.join(str(float(c.longitude)) for c in missing),
        'current': 'temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,weather_code',
    }

    try:
        r = requests.get(OPEN_METEO_URL, params=params, timeout=4)
        r.raise_for_status()
        payload = r.json()
        entries = payload if isinstance(payload, list) else [payload]
        for c, item in zip(missing, entries):
            if 'current' in item:
                w = parse_current_block(item['current'])
                cache.set(f'weather:circuit:{c.pk}', w, CACHE_SECONDS)
                result[c.pk] = w
    except (requests.RequestException, ValueError, KeyError, TypeError):
        pass

    return result

   