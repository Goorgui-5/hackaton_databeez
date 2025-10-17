"""
Module d'extraction des données depuis les APIs externes
- OpenWeather One Call 3.0
- FAO/FAOSTAT
- Copernicus
"""

import os
import requests
from typing import Dict, List, Optional
from datetime import datetime
import pandas as pd
from loguru import logger
from dotenv import load_dotenv

load_dotenv()


class WeatherDataExtractor:
    """Extracteur de données météorologiques depuis OpenWeather API"""

    def __init__(self):
        self.api_key = os.getenv("OPENWEATHER_API_KEY")
        self.base_url = os.getenv("OPENWEATHER_BASE_URL", "https://api.openweathermap.org/data/3.0")

        if not self.api_key:
            raise ValueError("OPENWEATHER_API_KEY n'est pas définie dans .env")

    def get_current_weather(self, latitude: float, longitude: float) -> Dict:
        """
        Récupère les données météo actuelles pour une localisation

        Args:
            latitude: Latitude du champ agricole
            longitude: Longitude du champ agricole

        Returns:
            Dict contenant les données météo actuelles
        """
        try:
            url = f"{self.base_url}/onecall"
            params = {
                "lat": latitude,
                "lon": longitude,
                "appid": self.api_key,
                "units": "metric",  # Celsius
                "exclude": "minutely,alerts"
            }

            response = requests.get(url, params=params)
            response.raise_for_status()

            data = response.json()
            logger.info(f"Données météo récupérées pour ({latitude}, {longitude})")

            return data

        except requests.exceptions.RequestException as e:
            logger.error(f"Erreur lors de la récupération des données météo: {e}")
            raise

    def get_forecast(self, latitude: float, longitude: float, days: int = 7) -> List[Dict]:
        """
        Récupère les prévisions météo pour les prochains jours

        Args:
            latitude: Latitude du champ agricole
            longitude: Longitude du champ agricole
            days: Nombre de jours de prévision

        Returns:
            Liste des prévisions journalières
        """
        try:
            data = self.get_current_weather(latitude, longitude)
            forecasts = data.get("daily", [])[:days]

            logger.info(f"Prévisions {days} jours récupérées pour ({latitude}, {longitude})")

            return forecasts

        except Exception as e:
            logger.error(f"Erreur lors de la récupération des prévisions: {e}")
            raise


class AgriculturalDataExtractor:
    """Extracteur de données agricoles depuis FAO et Copernicus"""

    def __init__(self):
        self.fao_api_key = os.getenv("FAO_API_KEY")
        self.fao_base_url = os.getenv("FAO_BASE_URL", "https://fenixservices.fao.org/faostat/api/v1")

    def get_crop_data(self, country_code: str = "SN", crop: str = "rice") -> pd.DataFrame:
        """
        Récupère les données de production agricole depuis FAO

        Args:
            country_code: Code pays (ex: SN pour Sénégal)
            crop: Type de culture

        Returns:
            DataFrame avec les données agricoles
        """
        try:
            # TODO: Implémenter l'appel API FAO
            # Pour l'instant, retourne des données exemple
            logger.warning("Utilisation de données agricoles simulées")

            data = {
                "crop": [crop] * 5,
                "year": [2019, 2020, 2021, 2022, 2023],
                "production_tons": [100000, 105000, 98000, 110000, 112000],
                "area_hectares": [50000, 51000, 49000, 52000, 53000]
            }

            return pd.DataFrame(data)

        except Exception as e:
            logger.error(f"Erreur lors de la récupération des données FAO: {e}")
            raise


def extract_all_data(latitude: float, longitude: float) -> Dict:
    """
    Fonction principale pour extraire toutes les données nécessaires

    Args:
        latitude: Latitude du champ
        longitude: Longitude du champ

    Returns:
        Dict contenant toutes les données extraites
    """
    weather_extractor = WeatherDataExtractor()
    agri_extractor = AgriculturalDataExtractor()

    data = {
        "timestamp": datetime.now().isoformat(),
        "location": {"latitude": latitude, "longitude": longitude},
        "weather": weather_extractor.get_current_weather(latitude, longitude),
        "forecast": weather_extractor.get_forecast(latitude, longitude),
        "agricultural_data": agri_extractor.get_crop_data().to_dict()
    }

    logger.info("Extraction complète des données réussie")

    return data


if __name__ == "__main__":
    # Exemple: Dakar, Sénégal
    DAKAR_LAT = 14.7167
    DAKAR_LON = -17.4677

    data = extract_all_data(DAKAR_LAT, DAKAR_LON)
    print(f"Données extraites: {list(data.keys())}")
