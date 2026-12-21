import math


# Default coordinates for supported cities

CITY_COORDINATES = {
    "bengaluru": (12.9716, 77.5946),
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.6139, 77.2090),
    "hyderabad": (17.3850, 78.4867),
    "pune": (18.5204, 73.8567),
    "chennai": (13.0827, 80.2707)
}


# Get user coordinates

def get_user_coordinates(user):

    if user.lat is not None and user.lng is not None:

        return user.lat, user.lng

    return CITY_COORDINATES.get(
        user.city.strip().lower()
    )


# Calculate distance using Haversine formula

def calculate_distance(lat1, lng1, lat2, lng2):

    radius = 6371

    lat1 = math.radians(lat1)
    lng1 = math.radians(lng1)

    lat2 = math.radians(lat2)
    lng2 = math.radians(lng2)

    dlat = lat2 - lat1
    dlng = lng2 - lng1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlng / 2) ** 2
    )

    a = min(1, max(0, a))

    c = 2 * math.asin(math.sqrt(a))

    return round(radius * c, 2)


# Calculate distance from user to restaurant

def restaurant_distance(user, restaurant):

    coordinates = get_user_coordinates(user)

    if coordinates is None:
        return None

    lat, lng = coordinates

    return calculate_distance(
        lat,
        lng,
        restaurant.lat,
        restaurant.lng
    )


# Calculate delivery ETA

def calculate_eta(user, restaurant, dish):

    distance = restaurant_distance(
        user,
        restaurant
    )

    if distance is None:
        return None

    # Assumed average delivery speed: 25 km/h

    travel_minutes = math.ceil(
        (distance / 25) * 60
    )

    return dish.prep_minutes + travel_minutes