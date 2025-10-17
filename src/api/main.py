"""
API FastAPI pour la plateforme météo agricole
"""

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import os

# Configuration
app = FastAPI(
    title="API Météo Agricole",
    description="API pour prévisions météo et recommandations agricoles",
    version="0.1.0"
)

# CORS pour frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # À restreindre en production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Modèles Pydantic
class FieldCreate(BaseModel):
    name: str
    latitude: float
    longitude: float
    crop_type: Optional[str] = None
    area_hectares: Optional[float] = None


class WeatherResponse(BaseModel):
    temperature: float
    humidity: float
    description: str
    timestamp: datetime


class ForecastResponse(BaseModel):
    date: datetime
    temp_min: float
    temp_max: float
    rain_mm: float
    irrigation_need_mm: Optional[float] = None
    disease_risk: Optional[str] = None


class IrrigationRecommendation(BaseModel):
    date: datetime
    irrigation_needed: bool
    water_amount_mm: float
    reason: str


# Routes
@app.get("/")
async def root():
    """Route racine"""
    return {
        "message": "Bienvenue sur l'API Météo Agricole",
        "version": "0.1.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """Health check pour monitoring"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }


@app.post("/api/fields", status_code=201)
async def create_field(field: FieldCreate):
    """
    Créer un nouveau champ agricole
    """
    try:
        from etl.load import DatabaseLoader

        loader = DatabaseLoader()
        field_id = loader.create_field(
            name=field.name,
            latitude=field.latitude,
            longitude=field.longitude,
            crop_type=field.crop_type,
            area_hectares=field.area_hectares
        )

        return {
            "id": field_id,
            "message": "Champ créé avec succès",
            "field": field.dict()
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/weather/current")
async def get_current_weather(latitude: float, longitude: float):
    """
    Obtenir la météo actuelle pour une localisation
    """
    try:
        from etl.extract import WeatherDataExtractor
        from etl.transform import WeatherDataTransformer

        extractor = WeatherDataExtractor()
        transformer = WeatherDataTransformer()

        raw_data = extractor.get_current_weather(latitude, longitude)
        transformed = transformer.transform_current_weather(raw_data)

        return {
            "location": {"latitude": latitude, "longitude": longitude},
            "weather": transformed
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/weather/forecast")
async def get_weather_forecast(latitude: float, longitude: float, days: int = 7):
    """
    Obtenir les prévisions météo
    """
    try:
        from etl.extract import WeatherDataExtractor
        from etl.transform import WeatherDataTransformer

        extractor = WeatherDataExtractor()
        transformer = WeatherDataTransformer()

        raw_forecasts = extractor.get_forecast(latitude, longitude, days)
        df = transformer.transform_forecast(raw_forecasts)
        df_enriched = transformer.calculate_derived_features(df)

        forecasts = df_enriched.to_dict(orient='records')

        return {
            "location": {"latitude": latitude, "longitude": longitude},
            "forecasts": forecasts,
            "count": len(forecasts)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/predictions/irrigation")
async def get_irrigation_recommendations(latitude: float, longitude: float, days: int = 7):
    """
    Obtenir les recommandations d'irrigation
    """
    try:
        from etl.extract import WeatherDataExtractor
        from etl.transform import WeatherDataTransformer

        extractor = WeatherDataExtractor()
        transformer = WeatherDataTransformer()

        raw_forecasts = extractor.get_forecast(latitude, longitude, days)
        df = transformer.transform_forecast(raw_forecasts)
        df_enriched = transformer.calculate_derived_features(df)

        recommendations = []
        for _, row in df_enriched.iterrows():
            irrigation_need = row.get('irrigation_need_mm', 0)

            if irrigation_need > 5:
                recommendation = {
                    "date": row['date'],
                    "irrigation_needed": True,
                    "water_amount_mm": round(irrigation_need, 2),
                    "reason": f"Besoin en eau estimé: {irrigation_need:.1f}mm (ET0 - pluie)"
                }
            else:
                recommendation = {
                    "date": row['date'],
                    "irrigation_needed": False,
                    "water_amount_mm": 0,
                    "reason": "Pluie suffisante ou faible évapotranspiration"
                }

            recommendations.append(recommendation)

        return {
            "location": {"latitude": latitude, "longitude": longitude},
            "recommendations": recommendations,
            "period_days": days
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/predictions/disease-risk")
async def get_disease_risk(latitude: float, longitude: float, days: int = 7):
    """
    Obtenir les risques de maladies agricoles
    """
    try:
        from etl.extract import WeatherDataExtractor
        from etl.transform import WeatherDataTransformer

        extractor = WeatherDataExtractor()
        transformer = WeatherDataTransformer()

        raw_forecasts = extractor.get_forecast(latitude, longitude, days)
        df = transformer.transform_forecast(raw_forecasts)
        df_enriched = transformer.calculate_derived_features(df)

        disease_alerts = []
        for _, row in df_enriched.iterrows():
            risk_level = row.get('disease_risk', 'unknown')

            if risk_level == 'high':
                alert = {
                    "date": row['date'],
                    "risk_level": risk_level,
                    "humidity": row.get('humidity'),
                    "temperature": row.get('temp_day'),
                    "recommendation": "Risque élevé de maladies fongiques. Surveiller les cultures."
                }
                disease_alerts.append(alert)
            elif risk_level == 'medium':
                alert = {
                    "date": row['date'],
                    "risk_level": risk_level,
                    "humidity": row.get('humidity'),
                    "temperature": row.get('temp_day'),
                    "recommendation": "Risque modéré. Inspection recommandée."
                }
                disease_alerts.append(alert)

        return {
            "location": {"latitude": latitude, "longitude": longitude},
            "alerts": disease_alerts,
            "alert_count": len(disease_alerts)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
